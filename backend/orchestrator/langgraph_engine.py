import uuid
from typing import Any
from backend.core.workflow_engine import WorkflowEngine
from backend.models.enums import EventType
from backend.observability.events import emit_event
from backend.orchestrator.graph import build_review_graph


class LangGraphWorkflowEngine(WorkflowEngine):
    """LangGraph implementation of WorkflowEngine."""

    def __init__(self) -> None:
        self._graph = build_review_graph()
        self._states: dict[str, dict[str, Any]] = {}

    async def run(self, review_id: str, initial_state: dict[str, Any]) -> dict[str, Any]:
        root_span = str(uuid.uuid4())
        await emit_event(
            review_id=review_id,
            agent="orchestrator",
            event_type=EventType.SPAN_START,
            span_id=root_span,
        )
        state = {**initial_state, "review_id": review_id, "parent_span": root_span, "raw_findings": []}
        result = await self._graph.ainvoke(state)
        self._states[review_id] = result
        await emit_event(
            review_id=review_id,
            agent="orchestrator",
            event_type=EventType.SPAN_END,
            span_id=root_span,
            outcome=result.get("status", "ok"),
            confidence=result.get("overall_confidence"),
        )
        return result

    async def resume(self, review_id: str, human_decision: dict[str, Any]) -> dict[str, Any]:
        state = self._states.get(review_id, {})
        state.update(human_decision)
        self._states[review_id] = state
        return state

    async def get_state(self, review_id: str) -> dict[str, Any] | None:
        return self._states.get(review_id)
