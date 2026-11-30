"""MICHAEL worker process scaffold.

Queue consumption is intentionally not enabled until a queue provider and
its credentials are configured. This avoids silently running a polling loop
against production tables with incomplete retry/lease semantics.
"""
import asyncio
import logging
import os

logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"))
log = logging.getLogger("michael.worker")

async def main() -> None:
    log.info("MICHAEL worker booted; no queue adapter configured")
    while True:
        await asyncio.sleep(60)

if __name__ == "__main__":
    asyncio.run(main())
