import json
from typing import Any
from backend.database.postgres import get_asyncpg_pool


class TigerClient:
    """Asyncpg client for TimescaleDB-HA code_chunks (DiskANN + GIN FTS)."""

    async def upsert_chunk(
        self,
        repo: str,
        path: str,
        chunk_index: int,
        content: str,
        embedding: list[float],
        language: str | None = None,
        symbol_name: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> None:
        pool = await get_asyncpg_pool()
        vec_str = "[" + ",".join(str(x) for x in embedding) + "]"
        async with pool.acquire() as conn:
            await conn.execute(
                """
                INSERT INTO code_chunks (repo, path, chunk_index, language, symbol_name, content, embedding, metadata)
                VALUES ($1, $2, $3, $4, $5, $6, $7::vector, $8::jsonb)
                ON CONFLICT (repo, path, chunk_index) DO UPDATE SET
                    content = EXCLUDED.content,
                    embedding = EXCLUDED.embedding,
                    language = EXCLUDED.language,
                    symbol_name = EXCLUDED.symbol_name,
                    metadata = EXCLUDED.metadata,
                    updated_at = NOW()
                """,
                repo,
                path,
                chunk_index,
                language,
                symbol_name,
                content,
                vec_str,
                json.dumps(metadata or {}),
            )

    async def search_ann(self, repo: str, embedding: list[float], limit: int = 10) -> list[dict[str, Any]]:
        pool = await get_asyncpg_pool()
        vec_str = "[" + ",".join(str(x) for x in embedding) + "]"
        async with pool.acquire() as conn:
            rows = await conn.fetch(
                """
                SELECT id::text, repo, path, chunk_index, symbol_name, content,
                       1 - (embedding <=> $1::vector) AS score
                FROM code_chunks
                WHERE repo = $2
                ORDER BY embedding <=> $1::vector
                LIMIT $3
                """,
                vec_str,
                repo,
                limit,
            )
        return [dict(r) for r in rows]

    async def search_fts(self, repo: str, query_text: str, limit: int = 10) -> list[dict[str, Any]]:
        pool = await get_asyncpg_pool()
        async with pool.acquire() as conn:
            rows = await conn.fetch(
                """
                SELECT id::text, repo, path, chunk_index, symbol_name, content,
                       ts_rank_cd(content_tsv, plainto_tsquery('english', $1)) AS score
                FROM code_chunks
                WHERE repo = $2 AND content_tsv @@ plainto_tsquery('english', $1)
                ORDER BY score DESC
                LIMIT $3
                """,
                query_text,
                repo,
                limit,
            )
        return [dict(r) for r in rows]
