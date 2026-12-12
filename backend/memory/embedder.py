import httpx
from backend.config import get_settings


class OllamaEmbedder:
    """Generates 768-dim embeddings via Ollama nomic-embed-text."""

    def __init__(self, base_url: str | None = None, model: str | None = None) -> None:
        settings = get_settings()
        self.base_url = (base_url or settings.ollama_base_url).rstrip("/")
        self.api_key = settings.ollama_api_key
        self.model = model or settings.embed_model

    async def embed(self, text: str) -> list[float]:
        headers = {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}
        payload = {"model": self.model, "input": text}
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(f"{self.base_url}/embeddings", json=payload, headers=headers)
            resp.raise_for_status()
            data = resp.json()
        return data["data"][0]["embedding"]
