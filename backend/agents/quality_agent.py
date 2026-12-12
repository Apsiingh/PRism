from backend.agents.base_agent import BaseSpecialistAgent
from backend.models.enums import AgentType


class QualityAgent(BaseSpecialistAgent):
    agent_type = AgentType.QUALITY
    system_prompt = (
        "You are a Staff Software Engineer. Analyze the PR diff for correctness bugs, race conditions, "
        "resource leaks, N+1 queries, unhandled errors, and maintainability regressions. "
        "Avoid style nitpicks; surface only high-value findings."
    )
