from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from backend.api.economics_router import router as economics_router
from backend.api.hitl_router import router as hitl_router
from backend.api.reviews import router as reviews_router
from backend.database.postgres import close_db
from backend.memory.redis_client import close_redis
from backend.observability.logging import configure_logging
from backend.webhook_receiver.router import router as webhook_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    configure_logging()
    yield
    await close_db()
    await close_redis()


app = FastAPI(title="PRism", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(webhook_router)
app.include_router(reviews_router)
app.include_router(hitl_router)
app.include_router(economics_router)


@app.get("/health")
async def health():
    return {"status": "ok", "service": "prism"}
