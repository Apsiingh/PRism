import operator
from typing import Annotated, Any, TypedDict
from backend.models.findings import Finding


class ReviewGraphState(TypedDict, total=False):
    review_id: str
    repo: str
    pr_number: int
    head_sha: str
    diff: str
    context_chunks: list[dict[str, Any]]
    raw_findings: Annotated[list[Finding], operator.add]
    merged_findings: list[Finding]
    overall_confidence: float
    requires_hitl: bool
    hitl_reason: str
    status: str
    summary: str
    parent_span: str
    specialist_role: str
