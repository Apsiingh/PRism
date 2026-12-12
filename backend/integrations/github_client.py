import httpx
from backend.config import get_settings
from backend.models.findings import Finding


class GitHubClient:
    def __init__(self, token: str | None = None) -> None:
        self.token = token if token is not None else get_settings().github_token
        self.base_url = "https://api.github.com"

    def _headers(self, accept: str = "application/vnd.github+json") -> dict[str, str]:
        headers = {"Accept": accept, "X-GitHub-Api-Version": "2022-11-28"}
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        return headers

    async def fetch_pr_diff(self, repo: str, pr_number: int) -> str:
        url = f"{self.base_url}/repos/{repo}/pulls/{pr_number}"
        async with httpx.AsyncClient(timeout=20.0) as client:
            resp = await client.get(url, headers=self._headers("application/vnd.github.v3.diff"))
            resp.raise_for_status()
            return resp.text

    async def post_review_comment(self, repo: str, pr_number: int, body: str) -> dict:
        if not self.token:
            return {"skipped": True, "reason": "GITHUB_TOKEN not configured"}
        url = f"{self.base_url}/repos/{repo}/issues/{pr_number}/comments"
        async with httpx.AsyncClient(timeout=20.0) as client:
            resp = await client.post(url, headers=self._headers(), json={"body": body})
            resp.raise_for_status()
            return resp.json()


def format_pr_summary(findings: list[Finding], overall_confidence: float) -> str:
    if not findings:
        return f"### PRism Automated Review\nNo actionable findings. Overall confidence: **{overall_confidence:.2f}**."
    lines = [
        f"### PRism Automated Review ({len(findings)} finding(s), confidence: **{overall_confidence:.2f}**)",
        "",
    ]
    for f in findings:
        lines.append(
            f"- **[{f.severity.value}]** `{f.file_path}:{f.line_start}-{f.line_end}` "
            f"({f.agent_type.value}, conf={f.confidence:.2f}): {f.summary}"
        )
        if f.suggestion:
            lines.append(f"  - Suggestion: {f.suggestion}")
    return "\n".join(lines)
