from fastapi import APIRouter, HTTPException
from backend.database.postgres import get_session
from backend.database.repository import ReviewRepository
from backend.observability.events import get_recent_events, get_review_trace

router = APIRouter(prefix="/api/reviews", tags=["reviews"])


@router.get("")
async def list_reviews(limit: int = 50, offset: int = 0):
    async with get_session() as session:
        records = await ReviewRepository(session).list_reviews(limit=limit, offset=offset)
    return [
        {
            "review_id": r.review_id,
            "repo": r.repo,
            "pr_number": r.pr_number,
            "head_sha": r.head_sha,
            "status": r.status,
            "overall_confidence": r.overall_confidence,
            "total_cost_usd": r.total_cost_usd,
            "summary": r.summary,
            "created_at": r.created_at,
        }
        for r in records
    ]


@router.get("/{review_id}")
async def get_review(review_id: str):
    async with get_session() as session:
        repo = ReviewRepository(session)
        r = await repo.get_review(review_id)
        if r is None:
            raise HTTPException(status_code=404, detail="Review not found")
        findings = await repo.get_findings(review_id)
    return {
        "review_id": r.review_id,
        "repo": r.repo,
        "pr_number": r.pr_number,
        "head_sha": r.head_sha,
        "status": r.status,
        "overall_confidence": r.overall_confidence,
        "total_cost_usd": r.total_cost_usd,
        "summary": r.summary,
        "findings": [
            {
                "id": str(f.id),
                "agent_type": f.agent_type,
                "severity": f.severity,
                "category": f.category,
                "summary": f.summary,
                "file_path": f.file_path,
                "line_start": f.line_start,
                "line_end": f.line_end,
                "suggestion": f.suggestion,
                "confidence": f.confidence,
                "rationale": f.rationale,
                "agent_agreement": f.agent_agreement,
            }
            for f in findings
        ],
    }


@router.get("/{review_id}/trace")
async def get_trace(review_id: str):
    return await get_review_trace(review_id)


@router.get("/events/recent")
async def recent_events(limit: int = 100):
    return await get_recent_events(limit=limit)
