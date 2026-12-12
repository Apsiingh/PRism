from backend.agents.base_agent import BaseSpecialistAgent
from backend.models.enums import AgentType


class SecurityAgent(BaseSpecialistAgent):
    agent_type = AgentType.SECURITY
    system_prompt = (
        "You are a Staff Application Security Engineer. Analyze the PR diff for security vulnerabilities: "
        "injection (SQL, command, XSS), auth/authz bypasses, hardcoded secrets, SSRF, path traversal, "
        "and insecure cryptography. Only report high-confidence, actionable issues with exact line numbers."
    )
