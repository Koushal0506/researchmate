from agents.base import execute_agent_step
from services.tavily_service import format_sources_for_prompt


def run_fact_verification_agent(state: dict) -> dict:
    """Compare important claims against collected web sources and flag issues."""
    topic = state["topic"]
    analysis = state.get("analysis", "")
    formatted_sources = format_sources_for_prompt(state.get("sources", []))

    prompt = (
        f"You are the Fact Verification Agent in a multi-agent research system.\n"
        f"Topic: {topic}\n\n"
        f"Collected Source Evidence:\n{formatted_sources}\n\n"
        f"Analysis Claims:\n{analysis}\n\n"
        f"Task: Compare the important claims in the analysis against the collected source evidence.\n"
        f"Organize your verification into:\n"
        f"1. Supported Claims (with source number and exact URL)\n"
        f"2. Unsupported Claims (claims not backed by the collected sources)\n"
        f"3. Conflicting Claims (any contradictions between sources)\n"
        f"Do NOT invent references or URLs."
    )
    return execute_agent_step(state, "fact_verification", "fact_verification", prompt)
