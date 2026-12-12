from fastapi import APIRouter
from backend.database.postgres import get_asyncpg_pool

router = APIRouter(prefix="/api/economics", tags=["economics"])


@router.get("/agent-health")
async def get_agent_health():
    pool = await get_asyncpg_pool()
    async with pool.acquire() as conn:
        try:
            rows = await conn.fetch(
                """
                SELECT bucket, agent, llm_calls, cost_usd, p95_ms, rejection_rate
                FROM agent_health_1m
                ORDER BY bucket DESC
                LIMIT 100
                """
            )
        except Exception:
            # Fallback for plain PostgreSQL without TimescaleDB continuous aggregates
            rows = await conn.fetch(
                """
                SELECT
                    date_trunc('minute', ts) AS bucket,
                    agent,
                    COUNT(*) FILTER (WHERE event_type = 'llm.call') AS llm_calls,
                    COALESCE(SUM(cost_usd), 0.0) AS cost_usd,
                    COALESCE(percentile_cont(0.95) WITHIN GROUP (ORDER BY latency_ms), 0.0) AS p95_ms,
                    CASE
                        WHEN COUNT(*) = 0 THEN 0.0
                        ELSE COUNT(*) FILTER (WHERE outcome IN ('error', 'rejected', 'timeout'))::DOUBLE PRECISION / COUNT(*)::DOUBLE PRECISION
                    END AS rejection_rate
                FROM agent_events
                GROUP BY bucket, agent
                ORDER BY bucket DESC
                LIMIT 100
                """
            )
    return [dict(r) for r in rows]
