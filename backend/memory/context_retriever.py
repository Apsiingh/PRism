import asyncio
from typing import Any
from backend.memory.embedder import OllamaEmbedder
from backend.memory.tiger_client import TigerClient


def reciprocal_rank_fusion(
    ann_results: list[dict[str, Any]],
    fts_results: list[dict[str, Any]],
    k: int = 60,
    top_n: int = 8,
) -> list[dict[str, Any]]:
    """Fuse DiskANN ANN and GIN FTS ranked lists using Reciprocal Rank Fusion (RRF)."""
    scores: dict[str, float] = {}
    items: dict[str, dict[str, Any]] = {}

    for rank, item in enumerate(ann_results, start=1):
        cid = item["id"]
        scores[cid] = scores.get(cid, 0.0) + 1.0 / (k + rank)
        items[cid] = item

    for rank, item in enumerate(fts_results, start=1):
        cid = item["id"]
        scores[cid] = scores.get(cid, 0.0) + 1.0 / (k + rank)
        if cid not in items:
            items[cid] = item

    ranked = sorted(scores.items(), key=lambda kv: kv[1], reverse=True)[:top_n]
    fused = []
    for cid, rrf_score in ranked:
        doc = dict(items[cid])
        doc["rrf_score"] = rrf_score
        fused.append(doc)
    return fused


class ContextRetriever:
    """Hybrid codebase retriever: Ollama embedder + parallel DiskANN/FTS + RRF."""

    def __init__(self, embedder: OllamaEmbedder | None = None, tiger: TigerClient | None = None) -> None:
        self.embedder = embedder or OllamaEmbedder()
        self.tiger = tiger or TigerClient()

    async def retrieve(self, repo: str, diff_text: str, top_n: int = 8) -> list[dict[str, Any]]:
        if not diff_text.strip():
            return []
        query_snippet = diff_text[:2000]
        try:
            embedding = await self.embedder.embed(query_snippet)
            ann_task = self.tiger.search_ann(repo, embedding, limit=12)
            fts_task = self.tiger.search_fts(repo, query_snippet, limit=12)
            ann_results, fts_results = await asyncio.gather(ann_task, fts_task)
            return reciprocal_rank_fusion(ann_results, fts_results, top_n=top_n)
        except Exception:
            # Degrade gracefully if Ollama or DB index is empty/unavailable
            return []
