from backend.models.enums import AgentType, Severity
from backend.models.findings import Finding
from backend.orchestrator.nodes import deduplicate_findings


def test_deduplicate_overlapping_findings_keeps_highest_confidence():
    f1 = Finding(
        agent_type=AgentType.SECURITY,
        severity=Severity.HIGH,
        category="sqli",
        summary="SQL injection risk",
        file_path="app/db.py",
        line_start=10,
        line_end=15,
        confidence=0.92,
    )
    f2 = Finding(
        agent_type=AgentType.QUALITY,
        severity=Severity.MEDIUM,
        category="query",
        summary="Raw SQL string",
        file_path="app/db.py",
        line_start=12,
        line_end=18,
        confidence=0.78,
    )
    f3 = Finding(
        agent_type=AgentType.DOCS,
        severity=Severity.LOW,
        category="docstring",
        summary="Missing docstring",
        file_path="app/db.py",
        line_start=40,
        line_end=42,
        confidence=0.85,
    )
    merged = deduplicate_findings([f2, f1, f3])
    assert len(merged) == 2
    assert merged[0].confidence == 0.92
    assert merged[0].agent_agreement == 2
    assert merged[1].file_path == "app/db.py"
    assert merged[1].line_start == 40
