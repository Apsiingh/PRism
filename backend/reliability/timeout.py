import asyncio
from collections.abc import Awaitable
from typing import TypeVar
from backend.core.exceptions import AgentTimeoutError

T = TypeVar("T")


async def with_timeout(coro: Awaitable[T], timeout_seconds: float, label: str = "operation") -> T:
    try:
        return await asyncio.wait_for(coro, timeout=timeout_seconds)
    except asyncio.TimeoutError as exc:
        raise AgentTimeoutError(f"{label} timed out after {timeout_seconds}s") from exc
