from dataclasses import dataclass
from backend.models.enums import Severity
from backend.models.findings import Finding


@dataclass(frozen=True)
class HITLGateDecision:
    requires_hitl: bool
    reason: str


def evaluate_hitl_gate(
    findings: list[Finding],
    overall_confidence: float,
    threshold: float = 0.75,
) -> HITLGateDecision:
    """Confidence-weighted HITL gate: escalate if confidence < threshold or any CRITICAL finding exists."""
    critical = [f for f in findings if f.severity == Severity.CRITICAL]
    if critical:
        return HITLGateDecision(
            requires_hitl=True,
            reason=f"{len(critical)} CRITICAL finding(s) detected; human approval required.",
        )
    if overall_confidence < threshold:
        return HITLGateDecision(
            requires_hitl=True,
            reason=f"Overall confidence {overall_confidence:.2f} is below threshold {threshold:.2f}.",
        )
    return HITLGateDecision(
        requires_hitl=False,
        reason=f"Auto-approved: confidence {overall_confidence:.2f} >= {threshold:.2f} with 0 CRITICAL findings.",
    )
