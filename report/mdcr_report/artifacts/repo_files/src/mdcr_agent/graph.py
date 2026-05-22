from __future__ import annotations

from collections.abc import Callable
from typing import Any

from .nodes import (
    build_traceability_model_node,
    build_review_context_model_node,
    convert_to_ccrab_tool_result_node,
    generate_review_findings_node,
    load_skills_node,
    locate_review_targets_node,
    normalize_ccrab_case_node,
    pure_llm_review_node,
    self_check_findings_node,
    validate_and_repair_node,
)
from .state import AgentState


class SequentialGraph:
    def __init__(self, nodes: list[Callable[[AgentState], AgentState]]):
        self.nodes = nodes

    def invoke(self, state: AgentState) -> AgentState:
        current = dict(state)
        for node in self.nodes:
            current = node(current)  # type: ignore[assignment]
        return current  # type: ignore[return-value]


def _build_langgraph(nodes: list[tuple[str, Callable[[AgentState], AgentState]]]) -> Any:
    try:
        from langgraph.graph import END, StateGraph
    except Exception:
        return SequentialGraph([node for _, node in nodes])

    graph = StateGraph(AgentState)
    for name, node in nodes:
        graph.add_node(name, node)
    graph.set_entry_point(nodes[0][0])
    for (from_name, _), (to_name, _) in zip(nodes, nodes[1:]):
        graph.add_edge(from_name, to_name)
    graph.add_edge(nodes[-1][0], END)
    return graph.compile()


def build_model_driven_graph() -> Any:
    return _build_langgraph(
        [
            ("load_skills", load_skills_node),
            ("normalize_ccrab_case", normalize_ccrab_case_node),
            ("build_review_context_model", build_review_context_model_node),
            ("locate_review_targets", locate_review_targets_node),
            ("generate_review_findings", generate_review_findings_node),
            ("validate_and_repair", validate_and_repair_node),
            ("self_check_findings", self_check_findings_node),
            ("convert_to_ccrab_tool_result", convert_to_ccrab_tool_result_node),
            ("build_traceability_model", build_traceability_model_node),
        ]
    )


def build_pure_llm_graph() -> Any:
    return _build_langgraph(
        [
            ("normalize_ccrab_case", normalize_ccrab_case_node),
            ("pure_llm_review", pure_llm_review_node),
            ("convert_to_ccrab_tool_result", convert_to_ccrab_tool_result_node),
            ("build_traceability_model", build_traceability_model_node),
        ]
    )
