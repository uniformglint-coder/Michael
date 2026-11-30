# MICHAEL

A personal AI assistant platform for natural conversation, persistent memory, voice, research, coding, file understanding, and tool-driven workflows.

The repository is public. Never commit credentials, user data, production exports, private keys, or environment files.

## Architecture
- Web: Next.js, deployed to Vercel.
- API: FastAPI, deployed as a separate container service.
- Workers: independent Python background processes.
- Auth and database: Supabase Auth + PostgreSQL.
- Vector retrieval: pgvector; dimensions must match the selected embedding model.
- Edge: Cloudflare DNS, WAF, CDN, R2 and Queues.

## Local development
Requirements: Node.js 20.11+, Python 3.12+, npm.
1. Copy .env.example to .env and configure local values.
2. Run npm install from the repository root.
3. In services/api, create a virtual environment, install requirements.txt, then run uvicorn app.main:app --reload --port 8000.
4. Run npm run dev:web from the root.

Set NEXT_PUBLIC_MICHAEL_API_URL to change the API URL. Set OPENAI_API_KEY and OPENAI_MODEL on the API service only.

## Security
- Never expose service-role keys or model keys through NEXT_PUBLIC_*.
- User-owned tables must have RLS and ownership policies.
- The initial chat route is a development scaffold and is not production-authenticated. Do not expose personal data or memory until auth middleware is implemented.
- Worker credentials and queue secrets remain server-side. Restrict CORS origins in production.

## Development status
The repository currently contains the web UI and a minimal model-backed API scaffold. Authentication, streaming, tool orchestration, memory extraction/retrieval, worker processing, tests, observability, voice, and production deployment hardening remain under active development.
