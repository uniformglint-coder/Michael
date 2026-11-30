# MICHAEL

A monorepo starter for a personal AI assistant. Current infrastructure target:
- Next.js web app (Vercel)
- FastAPI API + Python worker (container runtime)
- Supabase Postgres/Auth/pgvector
- Cloudflare edge, R2 and Queues (integration points)

## Current status

- Supabase foundation has been applied to the connected project `wvcoaqzsxptgriwpfevc`.
- The schema includes profiles, conversations, messages, memories, jobs and a private outbox.
- RLS is enabled on all six tables. The outbox is intentionally inaccessible to browser roles.
- The GitHub connector currently exposes no repository-creation operation and lists no repositories. This archive is a ready-to-push source scaffold; it has **not** been pushed to GitHub or deployed.
- The web app and API are starter implementations, not a production-ready autonomous agent. Provider/model credentials and deployment secrets must be configured outside source control.

## Repository layout

```text
apps/web/              Next.js App Router UI
services/api/          FastAPI API
services/worker/       Worker entrypoint placeholder
supabase/migrations/   Database migrations
infra/docker/          Local container setup
.github/workflows/     CI workflow
```

## Local development

Requirements: Node 22+, Python 3.12+, Docker (optional).

1. Copy `.env.example` to `.env` and fill in the server-side values.
2. Start API: `cd services/api && python -m venv .venv && . .venv/bin/activate && pip install -e . && uvicorn michael_api.main:app --reload --port 8000`
3. Start web: `npm install && npm run dev`
4. Open `http://localhost:3000`.

Never put the Supabase service-role key or model-provider key in a `NEXT_PUBLIC_*` variable.

## Environment

See `.env.example`. The API currently authenticates Supabase access tokens by asking Supabase Auth to validate the token. Model calls use an OpenAI-compatible chat-completions endpoint and are disabled until server-side provider configuration is supplied.

## Next engineering milestones

1. Add streaming responses and tool-call orchestration.
2. Add durable outbox dispatch + worker lease/retry/dead-letter semantics.
3. Add embedding generation with a model whose output dimension matches `vector(1536)`.
4. Add storage upload authorization and Cloudflare R2 integration.
5. Add automated RLS cross-user tests and provider contract tests.
6. Add voice, image generation, file ingestion, memory extraction and scheduled automations.
7. Deploy API and worker to a container host; connect the web project to GitHub/Vercel.
