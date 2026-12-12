from arq.connections import RedisSettings
from backend.config import get_settings
from backend.database.postgres import get_session
from backend.database.repository import ReviewRepository
from backend.orchestrator.langgraph_engine import LangGraphWorkflowEngine


async def run_pr_review_job(ctx: dict, review_id: str, repo: str, pr_number: int, head_sha: str, diff: str = "") -> dict:
    async with get_session() as session:
        await ReviewRepository(session).update_review_status(review_id, status="running")

    engine = LangGraphWorkflowEngine()
    result = await engine.run(
        review_id=review_id,
        initial_state={
            "repo": repo,
            "pr_number": pr_number,
            "head_sha": head_sha,
            "diff": diff,
        },
    )
    return {"review_id": review_id, "status": result.get("status")}


class WorkerSettings:
    functions = [run_pr_review_job]
    redis_settings = RedisSettings(
        host=get_settings().redis_host,
        port=get_settings().redis_port,
    )
