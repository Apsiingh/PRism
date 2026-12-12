from pydantic import BaseModel, Field
from backend.models.enums import AgentType, Severity


class Finding(BaseModel):
    agent_type: AgentType
    severity: Severity
    category: str = Field(..., min_length=1, max_length=120)
    summary: str = Field(..., min_length=1, max_length=500)
    file_path: str = Field(..., min_length=1)
    line_start: int = Field(..., ge=1)
    line_end: int = Field(..., ge=1)
    suggestion: str = ""
    confidence: float = Field(..., ge=0.0, le=1.0)
    rationale: str = ""
    agent_agreement: int = Field(default=1, ge=1)


class AgentFindingsResponse(BaseModel):
    """Structured output schema enforced on local LLM responses."""

    findings: list[Finding] = Field(default_factory=list)
