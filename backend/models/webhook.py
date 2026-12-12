from pydantic import BaseModel


class GitHubPRPayload(BaseModel):
    action: str
    number: int
    repo_full_name: str
    head_sha: str
    title: str = ""
    author: str = ""
    diff_url: str = ""
