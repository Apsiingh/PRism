import uuid
from fastapi import APIRouter, Header, HTTPException, Request
from arq import create_pool
from arq.connections import RedisSettings
from backend.config import get_settings
from backend.database.postgres import get_session
from backend.database.repository import ReviewRepository
from backend.reliability.idempotency import claim_delivery_id
from backend.webhook_receiver.parser import parse_pull_request_webhook
from backend.webhook_receiver.validator import verify_github_signature

router = APIRouter(prefix="/webhook", tags=["webhook"])


@router.post("/github")
async def github_webhook(
    request: Request,
    x_hub_signature_256: str | None = Header(default=None),
    x_github_delivery: str | None = Header(default=None),
    x_github_event: str = Header(default="pull_request"),
):
    settings = get_settings()
    body = await request.body()

    if not verify_github_signature(body, x_hub_signature_256, settings.github_webhook_secret):
        raise HTTPException(status_code=401, detail="Invalid X-Hub-Signature-256")

    delivery_id = x_github_delivery or str(uuid.uuid4())
    data = await request.json()
    pr_payload = parse_pull_request_webhook(data)
    if pr_payload is None:
        return {"status": "ignored", "event": x_github_event}

    review_id = f"{pr_payload.repo_full_name.replace('/', '_')}-pr-{pr_payload.number}-{pr_payload.head_sha[:7]}"

    async with get_session() as session:
        is_new = await claim_delivery_id(session, delivery_id, x_github_event)
        if not is_new:
            return {"status": "duplicate", "delivery_id": delivery_id}
        repo = ReviewRepository(session)
        existing = await repo.get_review(review_id)
        if existing is None:
            await repo.create_review(
                review_id=review_id,
                repo=pr_payload.repo_full_name,
                pr_number=pr_payload.number,
                head_sha=pr_payload.head_sha,
                status="pending",
            )

    redis_pool = await create_pool(RedisSettings(host=settings.redis_host, port=settings.redis_port))
    try:
        await redis_pool.enqueue_job(
            "run_pr_review_job",
            review_id=review_id,
            repo=pr_payload.repo_full_name,
            pr_number=pr_payload.number,
            head_sha=pr_payload.head_sha,
        )
    finally:
        await redis_pool.aclose()

    return {"status": "queued", "review_id": review_id, "delivery_id": delivery_id}
