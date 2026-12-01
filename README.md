# MICHAEL

MICHAEL is an independently developed AI project. Its long-term objective is to own its model architecture, training process, model weights, inference runtime, memory, and tools. It is not designed as a wrapper around a commercial AI API.

This repository is public. Never commit credentials, private datasets, user data, model checkpoints, or environment files.

## Architecture

- **Web:** Next.js + React, deployed on Vercel.
- **Application API:** FastAPI for authentication, conversations, memory records, and orchestration.
- **MICHAEL Brain:** a separate Python/PyTorch decoder-only Transformer with its own tokenizer, training loop, checkpoint format, and inference API.
- **Training:** offline GPU training from properly licensed and curated text corpora.
- **Database:** Supabase Auth + PostgreSQL + pgvector.
- **Worker:** separate Python process for background jobs.
- **Edge:** Cloudflare for DNS, WAF, and CDN.

The application API calls only the private MICHAEL Brain service for generation. No third-party model API is part of the chat path.

## Repository layout

- apps/web — authenticated Next.js interface.
- services/api — FastAPI application and Supabase integration.
- services/brain — MICHAEL's model architecture, byte tokenizer, training loop, and inference server.
- services/worker — independent background worker.
- supabase/migrations — database schema and row-level security.

## Model status

The first MICHAEL Brain implementation is a small, randomly initialized 4-layer Transformer baseline. It is a research and engineering starting point, not a capable assistant yet. The model must be trained and evaluated before it can produce useful responses. Building a competitive foundation model requires substantial licensed data, GPU compute, evaluation, and iterative training.

Read services/brain/README.md for the training and inference workflow. Trained checkpoint files must be stored privately and must never be committed to this public repository.

## Local development

1. Copy .env.example to .env and configure Supabase.
2. Install web dependencies from the repository root with npm install.
3. Run the web app with npm run dev:web.
4. Install services/api/requirements.txt and run the API with uvicorn app.main:app --reload --port 8000 from services/api.
5. Install services/brain/requirements.txt and follow services/brain/README.md to train a checkpoint and start the brain service on port 8100.
6. Set MICHAEL_BRAIN_URL for the API to the private brain service URL.
7. Run the worker separately with its server-side database credentials.

The API returns an explicit unavailable response if MICHAEL Brain is not configured or has no trained checkpoint. It does not silently fall back to an outside model.

## Security

- Never expose Supabase service-role keys, database credentials, model checkpoints, or training data to browser code.
- Keep the Brain service private; only the API should be able to call generation.
- Use licensed or otherwise authorized training data and maintain dataset provenance.
- Add rate limits, abuse monitoring, audit logging, and production safety evaluation before public launch.

## Current state

Supabase schema and user-isolated RLS were previously applied. The web build has succeeded in a user-provided Vercel build log. The independent model runtime and API integration are now under development; no trained MICHAEL checkpoint or GPU deployment is claimed to exist.
