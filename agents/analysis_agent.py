from agents.base import execute_agent_step
from services.tavily_service import format_sources_for_prompt


def run_analysis_agent(state: dict) -> dict:
    """Analyze collected web research notes and identify key findings."""
    topic = state["topic"]
    depth = state.get("depth", "standard")
    research_notes = state.get("research_notes", "")
    formatted_sources = format_sources_for_prompt(state.get("sources", []))

    prompt = (
        f"You are the Analysis Agent in a multi-agent research system.\n"
        f"Topic: {topic} (Depth: {depth})\n\n"
        f"Organized Research Notes:\n{research_notes}\n\n"
        f"Collected Sources:\n{formatted_sources}\n\n"
        f"Task: Analyze the collected information. Identify key findings, patterns, "
        f"strengths, limitations, and notable disagreements across sources. "
        f"Reference source numbers [1], [2], etc. Do NOT invent references."
    )
    return execute_agent_step(state, "analysis", "analysis", prompt)
