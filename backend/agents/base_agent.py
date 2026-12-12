import uuid
from typing import Any
from backend.config import get_settings
from backend.models.enums import AgentType, EventType
from backend.models.findings import AgentFindingsResponse, Finding
from backend.observability.events import emit_event
from backend.reliability.circuit_breaker import CircuitBreaker
from backend.reliability.retry import retry_async
from backend.reliability.timeout import with_timeout
from backend.tools.llm_client import OllamaLLMClient


class BaseSpecialistAgent:
    agent_type: AgentType
    system_prompt: str

    def __init__(self, llm_client: OllamaLLMClient | None = None) -> None:
        self.llm = llm_client or OllamaLLMClient()
        self.breaker = CircuitBreaker()

    async def review(
        self,
        review_id: str,
        diff: str,
        context_chunks: list[dict[str, Any]],
        parent_span: str | None = None,
    ) -> list[Finding]:
        settings = get_settings()
        span_id = str(uuid.uuid4())
        await emit_event(
            review_id=review_id,
            agent=self.agent_type.value,
            event_type=EventType.SPAN_START,
            span_id=span_id,
            parent_span=parent_span,
        )

        context_text = "\n\n".join(
            f"[{c.get('path', 'unknown')}] (score={c.get('rrf_score', 0):.3f}):\n{c.get('content', '')[:600]}"
            for c in context_chunks[:5]
        )
        user_prompt = (
            f"Review the following PR diff as the {self.agent_type.value} specialist.\n"
            f"Only report high-signal, actionable findings. Return an empty list if none.\n\n"
            f"=== CODEBASE CONTEXT ===\n{context_text or 'None'}\n\n"
            f"=== PR DIFF ===\n{diff[:8000]}"
        )

        self.breaker.check()
        try:
            async def _call():
                return await self.llm.generate_structured(
                    system_prompt=self.system_prompt,
                    user_prompt=user_prompt,
                    response_model=AgentFindingsResponse,
                )

            response, metrics = await with_timeout(
                retry_async(_call, retries=1),
                timeout_seconds=settings.agent_timeout_seconds,
                label=f"{self.agent_type.value}_agent",
            )
            self.breaker.record_success()

            # Normalize agent_type on each finding
            findings = [f.model_copy(update={"agent_type": self.agent_type}) for f in response.findings]
            avg_conf = sum(f.confidence for f in findings) / len(findings) if findings else 1.0

            await emit_event(
                review_id=review_id,
                agent=self.agent_type.value,
                event_type=EventType.LLM_CALL,
                parent_span=span_id,
                model=self.llm.model,
                tokens_in=int(metrics["tokens_in"]),
                tokens_out=int(metrics["tokens_out"]),
                cost_usd=float(metrics["cost_usd"]),
                latency_ms=float(metrics["latency_ms"]),
                outcome="ok",
                confidence=avg_conf,
                payload={"finding_count": len(findings)},
            )
            await emit_event(
                review_id=review_id,
                agent=self.agent_type.value,
                event_type=EventType.SPAN_END,
                span_id=span_id,
                parent_span=parent_span,
                outcome="ok",
                confidence=avg_conf,
            )
            return findings
        except Exception as exc:
            self.breaker.record_failure()
            await emit_event(
                review_id=review_id,
                agent=self.agent_type.value,
                event_type=EventType.SPAN_END,
                span_id=span_id,
                parent_span=parent_span,
                outcome="error",
                payload={"error": str(exc)},
            )
            return []
