"""MICHAEL background job worker.

Runs independently from the web/API deployment. Requires DATABASE_URL with a
server-side PostgreSQL credential. Jobs are claimed atomically with SKIP LOCKED.
"""
import asyncio
import json
import logging
import os
import signal
from typing import Any

import asyncpg

logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"))
log = logging.getLogger("michael.worker")
DATABASE_URL = os.getenv("DATABASE_URL", "")
POLL_SECONDS = float(os.getenv("WORKER_POLL_SECONDS", "2"))


async def handle_job(kind: str, payload: dict[str, Any]) -> dict[str, Any]:
    if kind == "echo":
        return {"echo": payload}
    if kind == "maintenance.ping":
        return {"status": "ok"}
    raise ValueError(f"Unsupported job kind: {kind}")


async def claim_job(pool: asyncpg.Pool):
    async with pool.acquire() as conn:
        async with conn.transaction():
            await conn.execute(
                """
                update public.michael_jobs
                set status = case when attempts >= max_attempts then 'dead' else 'queued' end,
                    available_at = now(),
                    locked_at = null,
                    updated_at = now(),
                    last_error = coalesce(last_error, 'Worker lease expired')
                where status = 'running' and locked_at < now() - interval '10 minutes'
                """
            )
            return await conn.fetchrow(
                """
                with candidate as (
                  select id
                  from public.michael_jobs
                  where status = 'queued' and available_at <= now()
                  order by created_at
                  for update skip locked
                  limit 1
                )
                update public.michael_jobs as job
                set status = 'running',
                    attempts = attempts + 1,
                    locked_at = now(),
                    updated_at = now()
                from candidate
                where job.id = candidate.id
                returning job.id, job.kind, job.payload, job.attempts,
                          job.max_attempts
                """
            )


async def finish_job(pool: asyncpg.Pool, job_id, result: dict[str, Any]) -> None:
    async with pool.acquire() as conn:
        await conn.execute(
            """
            update public.michael_jobs
            set status = 'succeeded', result = $2::jsonb,
                locked_at = null, updated_at = now()
            where id = $1
            """,
            job_id,
            json.dumps(result),
        )


async def fail_job(pool: asyncpg.Pool, job, error: Exception) -> None:
    dead = job["attempts"] >= job["max_attempts"]
    delay = min(3600, 2 ** min(job["attempts"], 10))
    async with pool.acquire() as conn:
        await conn.execute(
            """
            update public.michael_jobs
            set status = $2,
                available_at = case when $2 = 'queued'
                  then now() + ($3 * interval '1 second') else available_at end,
                last_error = $4,
                locked_at = null,
                updated_at = now()
            where id = $1
            """,
            job["id"],
            "dead" if dead else "queued",
            delay,
            str(error)[:1000],
        )


async def run() -> None:
    if not DATABASE_URL:
        raise RuntimeError("DATABASE_URL must be configured for the worker service.")
    pool = await asyncpg.create_pool(DATABASE_URL, min_size=1, max_size=5)
    stopping = asyncio.Event()
    loop = asyncio.get_running_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        try:
            loop.add_signal_handler(sig, stopping.set)
        except NotImplementedError:
            pass
    log.info("MICHAEL worker started")
    try:
        while not stopping.is_set():
            job = await claim_job(pool)
            if job is None:
                try:
                    await asyncio.wait_for(stopping.wait(), timeout=POLL_SECONDS)
                except asyncio.TimeoutError:
                    pass
                continue
            try:
                payload = job["payload"] or {}
                if isinstance(payload, str):
                    payload = json.loads(payload)
                result = await handle_job(job["kind"], payload)
                await finish_job(pool, job["id"], result)
                log.info("job completed id=%s kind=%s", job["id"], job["kind"])
            except Exception as exc:
                await fail_job(pool, job, exc)
                log.exception("job failed id=%s kind=%s", job["id"], job["kind"])
    finally:
        await pool.close()
        log.info("MICHAEL worker stopped")


if __name__ == "__main__":
    asyncio.run(run())
