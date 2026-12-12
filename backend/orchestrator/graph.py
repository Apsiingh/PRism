from langgraph.graph import END, START, StateGraph
from langgraph.types import Send
from backend.orchestrator.nodes import aggregate_node, build_context_node, specialist_node
from backend.orchestrator.state import ReviewGraphState

SPECIALIST_ROLES = ("security", "quality", "tests", "docs")


def fan_out_specialists(state: ReviewGraphState) -> list[Send]:
    return [Send("specialist", {**state, "specialist_role": role}) for role in SPECIALIST_ROLES]


def build_review_graph():
    builder = StateGraph(ReviewGraphState)
    builder.add_node("build_context", build_context_node)
    builder.add_node("specialist", specialist_node)
    builder.add_node("aggregate", aggregate_node)

    builder.add_edge(START, "build_context")
    builder.add_conditional_edges("build_context", fan_out_specialists, ["specialist"])
    builder.add_edge("specialist", "aggregate")
    builder.add_edge("aggregate", END)

    return builder.compile()
