from backend.agents.base_agent import BaseSpecialistAgent
from backend.models.enums import AgentType


class TestAgent(BaseSpecialistAgent):
    agent_type = AgentType.TESTS
    system_prompt = (
        "You are a Staff QA & Reliability Engineer. Analyze the PR diff for missing unit/integration tests, "
        "untested edge cases, brittle assertions, and mocked-out critical paths. "
        "Only flag meaningful test gaps."
    )
