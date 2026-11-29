from agents.base import execute_agent_step
from services.tavily_service import (
    TavilyConfigError,
    TavilyRateLimitError,
    TavilyServiceError,
    format_sources_for_prompt,
    search_web,
)


def run_research_agent(state: dict) -> dict:
    """Search the web via Tavily and organize collected source information."""
    topic = state["topic"]
    depth = state.get("depth", "standard")
    statuses = dict(state.get("agent_statuses", {}))

    try:
        sources = search_web(topic=topic, depth=depth)
    except TavilyConfigError as exc:
        statuses["research"] = "failed"
        return {"agent_statuses": statuses, "error": str(exc), "error_code": 401}
    except TavilyRateLimitError as exc:
        statuses["research"] = "failed"
        return {"agent_statuses": statuses, "error": str(exc), "error_code": 429}
    except TavilyServiceError as exc:
        statuses["research"] = "failed"
        return {"agent_statuses": statuses, "error": str(exc), "error_code": 502}

    formatted_sources = format_sources_for_prompt(sources)
    prompt = (
        f"You are the Research Agent in a multi-agent research system.\n"
        f"Topic: {topic}\n"
        f"Depth: {depth}\n\n"
        f"Collected Web Sources:\n{formatted_sources}\n\n"
        f"Task: Organize the key information from the web sources above under clear headings "
        f"(Background, Key Facts, Applications). Cite sources using their numbers like [1], [2] "
        f"and preserve their exact URLs. Do NOT invent any sources or facts not present above."
    )

    result = execute_agent_step(state, "research", "research_notes", prompt)
    result["sources"] = sources
    return result
