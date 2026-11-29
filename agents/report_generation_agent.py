from agents.base import execute_agent_step


def run_report_generation_agent(state: dict) -> dict:
    """Combine all agent outputs and real source links into a final research report."""
    topic = state["topic"]
    depth = state.get("depth", "standard")
    research_notes = state.get("research_notes", "")
    analysis = state.get("analysis", "")
    fact_verification = state.get("fact_verification", "")
    summary = state.get("summary", "")
    sources = state.get("sources", [])

    source_list = "\n".join(
        f"[{i}] {s.get('title', 'Untitled')} - {s.get('url', '')}"
        for i, s in enumerate(sources, start=1)
    )

    prompt = (
        f"You are the Report Generation Agent in a multi-agent research system.\n"
        f"Topic: {topic} (Depth: {depth})\n\n"
        f"Executive Summary:\n{summary}\n\n"
        f"Key Analysis:\n{analysis}\n\n"
        f"Fact Verification:\n{fact_verification}\n\n"
        f"Research Notes:\n{research_notes}\n\n"
        f"Verified Source List (ONLY use these exact URLs):\n{source_list}\n\n"
        f"Task: Combine these outputs into a comprehensive, well-structured research report "
        f"using these exact markdown headings:\n"
        f"# Title\n"
        f"## Introduction\n"
        f"## Key Findings\n"
        f"## Detailed Analysis\n"
        f"## Advantages and Disadvantages\n"
        f"## Challenges and Future Scope\n"
        f"## Conclusion\n"
        f"## References\n\n"
        f"In the References section, include the exact source titles and URLs from the Verified Source List above. "
        f"Never invent or alter URLs."
    )
    return execute_agent_step(state, "report_generation", "final_report", prompt)
