from typing import Optional, TypedDict
from langgraph.graph import END, START, StateGraph

from agents.analysis_agent import run_analysis_agent
from agents.fact_verification_agent import run_fact_verification_agent
from agents.report_generation_agent import run_report_generation_agent
from agents.research_agent import run_research_agent
from agents.summary_agent import run_summary_agent

AGENT_ORDER = [
    "research",
    "analysis",
    "fact_verification",
    "summary",
    "report_generation",
]


class ResearchState(TypedDict, total=False):
    """Shared state passed between agents in the LangGraph workflow."""

    topic: str
    depth: str
    sources: list[dict]
    research_notes: str
    analysis: str
    fact_verification: str
    summary: str
    final_report: str
    agent_statuses: dict[str, str]
    error: Optional[str]
    error_code: Optional[int]


def _make_router(next_node: str):
    """Stop the workflow immediately if an agent recorded an error."""
    def _route(state: ResearchState) -> str:
        if state.get("error"):
            return END
        return next_node

    return _route


def build_research_graph():
    """Build and compile the 5-agent sequential LangGraph workflow."""
    graph = StateGraph(ResearchState)

    graph.add_node("research", run_research_agent)
    graph.add_node("analysis", run_analysis_agent)
    graph.add_node("fact_verification", run_fact_verification_agent)
    graph.add_node("summary", run_summary_agent)
    graph.add_node("report_generation", run_report_generation_agent)

    graph.add_edge(START, "research")
    graph.add_conditional_edges("research", _make_router("analysis"))
    graph.add_conditional_edges("analysis", _make_router("fact_verification"))
    graph.add_conditional_edges("fact_verification", _make_router("summary"))
    graph.add_conditional_edges("summary", _make_router("report_generation"))
    graph.add_edge("report_generation", END)

    return graph.compile()


research_graph = build_research_graph()


def create_initial_state(topic: str, depth: str = "standard") -> ResearchState:
    """Create the initial shared state for a research workflow run."""
    return {
        "topic": topic,
        "depth": depth,
        "sources": [],
        "research_notes": "",
        "analysis": "",
        "fact_verification": "",
        "summary": "",
        "final_report": "",
        "agent_statuses": {agent: "pending" for agent in AGENT_ORDER},
        "error": None,
        "error_code": None,
    }


def run_research_workflow(topic: str, depth: str = "standard") -> ResearchState:
    """Execute the full 5-agent workflow and return the final state."""
    initial_state = create_initial_state(topic, depth)
    return research_graph.invoke(initial_state)


def stream_research_workflow(topic: str, depth: str = "standard"):
    """Yield (node_name, update_dict) events as each agent executes."""
    initial_state = create_initial_state(topic, depth)
    for event in research_graph.stream(initial_state, stream_mode="updates"):
        for node_name, update in event.items():
            yield node_name, update
