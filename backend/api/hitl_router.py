from fastapi import APIRouter, HTTPException
from backend.database.postgres import get_session
from backend.database.repository import ReviewRepository
from backend.integrations.github_client import GitHubClient
from backend.models.enums import HITLStatus, ReviewStatus
from backend.models.review import HITLDecisionRequest

router = APIRouter(prefix="/api/hitl", tags=["hitl"])


@router.get("")
async def list_hitl_queue(status: str = "pending"):
    async with get_session() as session:
        items = await ReviewRepository(session).list_hitl_queue(status=status)
    return [
        {
            "id": str(i.id),
            "review_id": i.review_id,
            "reason": i.reason,
            "status": i.status,
            "reviewer": i.reviewer,
            "decision_notes": i.decision_notes,
            "created_at": i.created_at,
        }
        for i in items
    ]


@router.post("/{review_id}/decide")
async def decide_hitl(review_id: str, body: HITLDecisionRequest):
    async with get_session() as session:
        repo = ReviewRepository(session)
        review = await repo.get_review(review_id)
        if review is None:
            raise HTTPException(status_code=404, detail="Review not found")

        await repo.resolve_hitl(review_id, body.status.value, body.reviewer, body.decision_notes)
        new_status = ReviewStatus.POSTED.value if body.status == HITLStatus.APPROVED else ReviewStatus.REJECTED.value
        await repo.update_review_status(review_id, status=new_status)

    if body.status == HITLStatus.APPROVED and review.summary:
        await GitHubClient().post_review_comment(review.repo, review.pr_number, review.summary)

    return {"review_id": review_id, "status": body.status.value}
