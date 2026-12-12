from typing import Any
from backend.agents.docs_agent import DocsAgent
from backend.agents.quality_agent import QualityAgent
from backend.agents.security_agent import SecurityAgent
from backend.agents.test_agent import TestAgent
from backend.config import get_settings
from backend.database.postgres import get_session
from backend.database.repository import ReviewRepository
from backend.hitl.gate import evaluate_hitl_gate
from backend.integrations.github_client import GitHubClient, format_pr_summary
from backend.memory.context_retriever import ContextRetriever
from backend.models.enums import EventType, ReviewStatus
from backend.models.findings import Finding
from backend.observability.events import emit_event
from backend.orchestrator.state import ReviewGraphState

_AGENTS = {
    "security": SecurityAgent,
    "quality": QualityAgent,
    "tests": TestAgent,
    "docs": DocsAgent,
}


def deduplicate_findings(findings: list[Finding]) -> list[Finding]:
    """Merge overlapping (file_path, line_start..line_end) findings, keeping highest confidence and recording agreement."""
    merged: list[Finding] = []
    for candidate in sorted(findings, key=lambda f: f.confidence, reverse=True):
        matched_idx: int | None = None
        for idx, existing in enumerate(merged):
            if existing.file_path == candidate.file_path and not (
                candidate.line_end < existing.line_start or candidate.line_start > existing.line_end
            ):
                matched_idx = idx
                break
        if matched_idx is not None:
            existing = merged[matched_idx]
            merged[matched_idx] = existing.model_copy(
                update={"agent_agreement": existing.agent_agreement + 1}
            )
        else:
            merged.append(candidate)
    return merged


async def build_context_node(state: ReviewGraphState) -> dict[str, Any]:
    review_id = state["review_id"]
    diff = state.get("diff", "")
    if not diff:
        gh = GitHubClient()
        try:
            diff = await gh.fetch_pr_diff(state["repo"], state["pr_number"])
        except Exception:
            diff = ""

    retriever = ContextRetriever()
    chunks = await retriever.retrieve(state["repo"], diff, top_n=8)
    await emit_event(
        review_id=review_id,
        agent="orchestrator",
        event_type=EventType.TOOL_CALL,
        parent_span=state.get("parent_span"),
        outcome="ok",
        payload={"retrieved_chunks": len(chunks)},
    )
    return {"diff": diff, "context_chunks": chunks}


async def specialist_node(state: ReviewGraphState) -> dict[str, Any]:
    role = state["specialist_role"]
    agent_cls = _AGENTS[role]
    agent = agent_cls()
    findings = await agent.review(
        review_id=state["review_id"],
        diff=state.get("diff", ""),
        context_chunks=state.get("context_chunks", []),
        parent_span=state.get("parent_span"),
    )
    return {"raw_findings": findings}


async def aggregate_node(state: ReviewGraphState) -> dict[str, Any]:
    settings = get_settings()
    raw = state.get("raw_findings", [])
    merged = deduplicate_findings(raw)
    overall_conf = sum(f.confidence for f in merged) / len(merged) if merged else 1.0
    gate = evaluate_hitl_gate(merged, overall_conf, threshold=settings.hitl_confidence_threshold)

    review_id = state["review_id"]
    summary = format_pr_summary(merged, overall_conf)
    status = ReviewStatus.HITL_PENDING.value if gate.requires_hitl else ReviewStatus.POSTED.value

    async with get_session() as session:
        repo = ReviewRepository(session)
        await repo.save_findings(review_id, merged)
        await repo.update_review_status(
            review_id=review_id,
            status=status,
            overall_confidence=overall_conf,
            total_cost_usd=0.0,
            summary=summary,
        )
        if gate.requires_hitl:
            await repo.enqueue_hitl(review_id, gate.reason)

    if gate.requires_hitl:
        await emit_event(
            review_id=review_id,
            agent="hitl_gate",
            event_type=EventType.ESCALATION,
            parent_span=state.get("parent_span"),
            outcome="escalated",
            confidence=overall_conf,
            payload={"reason": gate.reason, "findings": len(merged)},
        )
    else:
        gh = GitHubClient()
        await gh.post_review_comment(state["repo"], state["pr_number"], summary)
        await emit_event(
            review_id=review_id,
            agent="hitl_gate",
            event_type=EventType.DECISION,
            parent_span=state.get("parent_span"),
            outcome="auto_posted",
            confidence=overall_conf,
            payload={"reason": gate.reason, "findings": len(merged)},
        )

    return {
        "merged_findings": merged,
        "overall_confidence": overall_conf,
        "requires_hitl": gate.requires_hitl,
        "hitl_reason": gate.reason,
        "status": status,
        "summary": summary,
    }
