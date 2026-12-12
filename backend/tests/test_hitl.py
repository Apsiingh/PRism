from backend.hitl.gate import evaluate_hitl_gate
from backend.models.enums import AgentType, Severity
from backend.models.findings import Finding


def test_hitl_auto_approves_high_confidence_without_critical():
    findings = [
        Finding(
            agent_type=AgentType.QUALITY,
            severity=Severity.MEDIUM,
            category="cleanup",
            summary="Unused import",
            file_path="main.py",
            line_start=1,
            line_end=1,
            confidence=0.90,
        )
    ]
    decision = evaluate_hitl_gate(findings, overall_confidence=0.90, threshold=0.75)
    assert decision.requires_hitl is False


def test_hitl_escalates_on_critical_finding():
    findings = [
        Finding(
            agent_type=AgentType.SECURITY,
            severity=Severity.CRITICAL,
            category="secret",
            summary="Hardcoded API key",
            file_path="config.py",
            line_start=5,
            line_end=5,
            confidence=0.99,
        )
    ]
    decision = evaluate_hitl_gate(findings, overall_confidence=0.99, threshold=0.75)
    assert decision.requires_hitl is True
    assert "CRITICAL" in decision.reason


def test_hitl_escalates_on_low_confidence():
    decision = evaluate_hitl_gate([], overall_confidence=0.60, threshold=0.75)
    assert decision.requires_hitl is True
