from agents.base import execute_agent_step


def run_summary_agent(state: dict) -> dict:
    """Generate a clear, structured summary from analysis and verification outputs."""
    topic = state["topic"]
    analysis = state.get("analysis", "")
    fact_verification = state.get("fact_verification", "")

    prompt = (
        f"You are the Summary Agent in a multi-agent research system.\n"
        f"Topic: {topic}\n\n"
        f"Analysis:\n{analysis}\n\n"
        f"Fact Verification Notes:\n{fact_verification}\n\n"
        f"Task: Produce a clear, structured executive summary of the verified findings, "
        f"highlighting key takeaways and noting any caveats raised during verification."
    )
    return execute_agent_step(state, "summary", "summary", prompt)
