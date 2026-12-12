from backend.memory.context_retriever import reciprocal_rank_fusion


def test_rrf_merges_and_boosts_overlapping_chunks():
    ann = [
        {"id": "a", "path": "auth.py", "content": "def login(): pass"},
        {"id": "b", "path": "db.py", "content": "def connect(): pass"},
    ]
    fts = [
        {"id": "b", "path": "db.py", "content": "def connect(): pass"},
        {"id": "c", "path": "api.py", "content": "def route(): pass"},
    ]
    fused = reciprocal_rank_fusion(ann, fts, k=60, top_n=3)
    assert [item["id"] for item in fused] == ["b", "a", "c"]
    assert fused[0]["rrf_score"] > fused[1]["rrf_score"]
