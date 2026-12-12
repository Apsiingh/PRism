class PRismError(Exception):
    """Base exception for PRism."""


class ValidationError(PRismError):
    """Raised when input or webhook validation fails."""


class DuplicateDeliveryError(PRismError):
    """Raised when an idempotency key has already been processed."""


class BudgetExceededError(PRismError):
    """Raised when review cost exceeds configured BudgetGuard limit."""


class CircuitOpenError(PRismError):
    """Raised when a circuit breaker is open."""


class AgentTimeoutError(PRismError):
    """Raised when a specialist agent exceeds its timeout."""


class WorkflowError(PRismError):
    """Raised on orchestration failure."""
