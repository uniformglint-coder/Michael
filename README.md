# MICHAEL

MICHAEL is a personal AI assistant platform for private conversations, persistent memory, voice, research, coding, file understanding, and tool-driven workflows.

This repository is public. Never commit credentials, user data, production exports, private keys, or environment files.

## Architecture

- **Web:** Next.js 15 + React 19, intended for Vercel.
- **API:** FastAPI, independently deployable as a Python service.
- **Worker:** separate Python process using PostgreSQL row locks and retry/backoff.
- **Auth and database:** Supabase Auth + PostgreSQL.
- **Vector retrieval:** pgvector with 1536-dimensional text-embedding-3-small embeddings.
- **Edge:** Cloudflare DNS/WAF/CDN; R2 can be added for files.

## Repository layout

- apps/web — authenticated Next.js workspace and chat UI.
- services/api — FastAPI, Supabase JWT validation, chat persistence, memory retrieval, and job enqueue.
- services/worker — independent PostgreSQL-backed background worker.
- supabase/migrations — database schema and RLS policies.

## Local development

Requirements: Node.js 20+, Python 3.12+, npm.

1. Copy .env.example to .env.
2. Set NEXT_PUBLIC_SUPABASE_URL and NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY for the web client.
3. Set SUPABASE_URL, SUPABASE_ANON_KEY, OPENAI_API_KEY, and OPENAI_MODEL for the API.
4. Install web dependencies from the root with npm install; start with npm run dev:web.
5. In services/api, install requirements.txt and run uvicorn app.main:app --reload --port 8000.
6. The worker requires DATABASE_URL with a server-side PostgreSQL credential. Run it from services/worker after installing its requirements.

## Implemented

- Supabase email/password sign-in and account creation.
- API-side Supabase Auth token validation.
- Per-user conversation and message persistence.
- Conversation list and history retrieval.
- OpenAI chat completions with configurable model.
- Per-user memory storage and pgvector similarity retrieval.
- Background job enqueue endpoint and independent worker with atomic SKIP LOCKED claims, bounded retries, exponential backoff, and dead-letter status.
- RLS on MICHAEL-owned tables.

## Security notes

- Never expose Supabase service-role/secret keys, database credentials, or model keys through NEXT_PUBLIC variables.
- MICHAEL user tables enforce row ownership with RLS. The worker connects with a server-side PostgreSQL credential and must never be exposed to the browser.
- API CORS must list only trusted frontend origins in production.
- Configure Supabase Auth email confirmation and password policies before public launch.
- Add rate limits, abuse monitoring, audit logging, and provider spend limits before inviting public users.

## Deployment status

The repository is connected and code is committed. Supabase database tables and RLS policies have been applied and verified. Vercel project creation was attempted but the connected Vercel account returned HTTP 403 (permission denied), so no deployment was created. Cloudflare DNS and production routing have not been changed.

This is a functional development foundation, not a finished public service. Voice, file ingestion, broader tool execution, operational dashboards, automated tests, and production hardening remain in progress.
