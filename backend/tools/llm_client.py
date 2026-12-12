import time
from typing import Type, TypeVar
import httpx
from pydantic import BaseModel
from backend.config import get_settings

T = TypeVar("T", bound=BaseModel)


class OllamaLLMClient:
    """OpenAI-compatible Ollama client with Pydantic JSON schema structured output."""

    def __init__(self, base_url: str | None = None, model: str | None = None, timeout: float = 60.0) -> None:
        settings = get_settings()
        self.base_url = (base_url or settings.ollama_base_url).rstrip("/")
        self.api_key = settings.ollama_api_key
        self.model = model or settings.review_model
        self.timeout = timeout

    async def generate_structured(
        self,
        system_prompt: str,
        user_prompt: str,
        response_model: Type[T],
        temperature: float = 0.1,
    ) -> tuple[T, dict[str, int | float]]:
        schema = response_model.model_json_schema()
        payload = {
            "model": self.model,
            "temperature": temperature,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "response_format": {
                "type": "json_schema",
                "json_schema": {
                    "name": response_model.__name__,
                    "strict": True,
                    "schema": schema,
                },
            },
        }
        headers = {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}
        t0 = time.perf_counter()
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            resp = await client.post(f"{self.base_url}/chat/completions", json=payload, headers=headers)
            resp.raise_for_status()
            data = resp.json()
        latency_ms = (time.perf_counter() - t0) * 1000.0
        content = data["choices"][0]["message"]["content"]
        usage = data.get("usage", {})
        parsed = response_model.model_validate_json(content)
        metrics = {
            "tokens_in": int(usage.get("prompt_tokens", 0)),
            "tokens_out": int(usage.get("completion_tokens", 0)),
            "latency_ms": latency_ms,
            "cost_usd": 0.0,  # 100% free local Ollama
        }
        return parsed, metrics
