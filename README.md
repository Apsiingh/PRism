# PRism — Multi-Agent AI Pull-Request Review System

100% free, local-first multi-agent PR review system built with TimescaleDB-HA, Redis/ARQ, Ollama (`qwen2.5-coder:3b` + `nomic-embed-text`), LangGraph, FastAPI, and Next.js.

## Quick Start

1. **Copy environment config:**
   ```bash
   cp .env.example .env
   ```

2. **Start local infrastructure (TimescaleDB-HA, Redis, Ollama):**
   ```bash
   docker compose up -d
   docker exec -it prism-ollama ollama pull qwen2.5-coder:3b
   docker exec -it prism-ollama ollama pull nomic-embed-text
   ```

3. **Run Backend API & ARQ Worker:**
   ```bash
   pip install -r backend/requirements.txt
   uvicorn backend.main:app --reload --port 8000
   arq backend.job_queue.arq_worker.WorkerSettings
   ```

4. **Run Next.js Dashboard:**
   ```bash
   cd frontend && npm install && npm run dev
   ```

5. **Forward GitHub Webhooks locally with smee.io:**
   ```bash
   npx smee-client --url https://smee.io/<your-channel> --target http://localhost:8000/webhook/github
   ```

6. **Run Unit Tests:**
   ```bash
   cd backend && pytest
   ```
