from typing import Any
from backend.models.webhook import GitHubPRPayload


def parse_pull_request_webhook(data: dict[str, Any]) -> GitHubPRPayload | None:
    action = data.get("action", "")
    if action not in {"opened", "synchronize", "reopened"}:
        return None
    pr = data.get("pull_request")
    repo = data.get("repository")
    if not pr or not repo:
        return None
    return GitHubPRPayload(
        action=action,
        number=int(pr["number"]),
        repo_full_name=repo["full_name"],
        head_sha=pr["head"]["sha"],
        title=pr.get("title", ""),
        author=pr.get("user", {}).get("login", ""),
        diff_url=pr.get("diff_url", ""),
    )
