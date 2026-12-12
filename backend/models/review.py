from datetime import datetime
from pydantic import BaseModel, Field
from backend.models.enums import HITLStatus, ReviewStatus
from backend.models.findings import Finding


class PRReviewRequest(BaseModel):
    review_id: str
    repo: str
    pr_number: int
    head_sha: str
    diff: str = ""
    title: str = ""
    author: str = ""


class PRReviewResult(BaseModel):
    review_id: str
    repo: str
    pr_number: int
    head_sha: str
    status: ReviewStatus
    overall_confidence: float = Field(ge=0.0, le=1.0)
    total_cost_usd: float = 0.0
    summary: str = ""
    findings: list[Finding] = Field(default_factory=list)
    created_at: datetime | None = None
    updated_at: datetime | None = None


class HITLDecisionRequest(BaseModel):
    status: HITLStatus
    reviewer: str = Field(..., min_length=1)
    decision_notes: str = ""
