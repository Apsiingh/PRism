import json
import uuid
from datetime import datetime, timezone
from typing import Any
from backend.database.postgres import get_asyncpg_pool
from backend.models.enums import EventType


async def emit_event(
    review_id: str,
    agent: str,
    event_type: EventType | str,
    span_id: str | None = None,
    parent_span: str | None = None,
    model: str | None = None,
    tokens_in: int = 0,
    tokens_out: int = 0,
    cost_usd: float = 0.0,
    latency_ms: float = 0.0,
    outcome: str | None = None,
    confidence: float | None = None,
    payload: dict[str, Any] | None = None,
) -> str:
    """Hot-path immutable event insert into TimescaleDB agent_events hypertable."""
    sid = span_id or str(uuid.uuid4())
    etype = event_type.value if isinstance(event_type, EventType) else event_type
    pool = await get_asyncpg_pool()
    async with pool.acquire() as conn:
        await conn.execute(
            """
            INSERT INTO agent_events (
                ts, review_id, agent, span_id, parent_span, event_type,
                model, tokens_in, tokens_out, cost_usd, latency_ms,
                outcome, confidence, payload
            ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14::jsonb)
            """,
            datetime.now(timezone.utc),
            review_id,
            agent,
            sid,
            parent_span,
            etype,
            model,
            tokens_in,
            tokens_out,
            cost_usd,
            latency_ms,
            outcome,
            confidence,
            json.dumps(payload or {}),
        )
    return sid


async def get_review_trace(review_id: str) -> list[dict[str, Any]]:
    pool = await get_asyncpg_pool()
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            """
            SELECT ts, review_id, agent, span_id, parent_span, event_type,
                   model, tokens_in, tokens_out, cost_usd, latency_ms,
                   outcome, confidence, payload
            FROM agent_events
            WHERE review_id = $1
            ORDER BY ts ASC
            """,
            review_id,
        )
    return [dict(r) for r in rows]


async def get_recent_events(limit: int = 100) -> list[dict[str, Any]]:
    pool = await get_asyncpg_pool()
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            """
            SELECT ts, review_id, agent, span_id, parent_span, event_type,
                   model, tokens_in, tokens_out, cost_usd, latency_ms,
                   outcome, confidence, payload
            FROM agent_events
            ORDER BY ts DESC
            LIMIT $1
            """,
            limit,
        )
    return [dict(r) for r in rows]
