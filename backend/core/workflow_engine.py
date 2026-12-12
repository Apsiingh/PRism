from abc import ABC, abstractmethod
from typing import Any


class WorkflowEngine(ABC):
    """Reversible orchestration abstraction so outer modules never import LangGraph."""

    @abstractmethod
    async def run(self, review_id: str, initial_state: dict[str, Any]) -> dict[str, Any]:
        """Execute a workflow from start to completion or HITL interrupt."""

    @abstractmethod
    async def resume(self, review_id: str, human_decision: dict[str, Any]) -> dict[str, Any]:
        """Resume an interrupted workflow with a human decision."""

    @abstractmethod
    async def get_state(self, review_id: str) -> dict[str, Any] | None:
        """Return the persisted workflow state for a review_id."""
