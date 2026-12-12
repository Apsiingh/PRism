from backend.agents.base_agent import BaseSpecialistAgent
from backend.models.enums import AgentType


class DocsAgent(BaseSpecialistAgent):
    agent_type = AgentType.DOCS
    system_prompt = (
        "You are a Staff Developer Experience Engineer. Analyze the PR diff for breaking API/config changes "
        "missing documentation, misleading docstrings, or outdated README/migration notes. "
        "Do not nitpick trivial internal comments."
    )
