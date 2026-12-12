from contextvars import ContextVar

_review_id_var: ContextVar[str] = ContextVar("review_id", default="")
_parent_span_var: ContextVar[str | None] = ContextVar("parent_span", default=None)


def set_workflow_context(review_id: str, parent_span: str | None = None) -> None:
    _review_id_var.set(review_id)
    _parent_span_var.set(parent_span)


def get_review_id() -> str:
    return _review_id_var.get()


def get_parent_span() -> str | None:
    return _parent_span_var.get()
