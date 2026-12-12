# Running PRism on Windows PowerShell

## 1. Start Infrastructure in Docker
```powershell
docker compose up -d
```

Pull the local Ollama models (first time only):
```powershell
docker exec -it prism-ollama ollama pull qwen2.5-coder:3b
docker exec -it prism-ollama ollama pull nomic-embed-text
```

## 2. Run Backend (FastAPI + ARQ Worker) Locally
**Terminal 1** — FastAPI API server:
```powershell
python -m uvicorn backend.main:app --reload --port 8000
```

**Terminal 2** — ARQ background worker:
```powershell
python -m arq backend.job_queue.arq_worker.WorkerSettings
```

## 3. Run Frontend (Next.js) Locally
**Terminal 3** — Next.js dashboard (using `npm.cmd`):
```powershell
cd frontend
npm.cmd run dev
```

## 4. URLs
- **Frontend Dashboard:** http://localhost:3000
- **Backend API / Docs:** http://localhost:8000/docs
- **Health Check:** http://localhost:8000/health

## 5. Optional: Forward GitHub Webhooks via smee.io
```powershell
npx.cmd smee-client --url https://smee.io/<your-channel> --target http://localhost:8000/webhook/github
```
