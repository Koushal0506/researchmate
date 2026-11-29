from services.gemini_service import (
    GeminiConfigError,
    GeminiRateLimitError,
    GeminiServiceError,
    generate_text,
)


def execute_agent_step(state: dict, agent_key: str, output_field: str, prompt: str) -> dict:
    """Run a single agent prompt via Gemini and update shared workflow state."""
    statuses = dict(state.get("agent_statuses", {}))

    if state.get("error"):
        return {"agent_statuses": statuses}

    try:
        output = generate_text(prompt)
    except GeminiConfigError as exc:
        statuses[agent_key] = "failed"
        return {"agent_statuses": statuses, "error": str(exc), "error_code": 401}
    except GeminiRateLimitError as exc:
        statuses[agent_key] = "failed"
        return {"agent_statuses": statuses, "error": str(exc), "error_code": 429}
    except GeminiServiceError as exc:
        statuses[agent_key] = "failed"
        return {"agent_statuses": statuses, "error": str(exc), "error_code": 502}
    except Exception as exc:
        statuses[agent_key] = "failed"
        return {
            "agent_statuses": statuses,
            "error": f"Unexpected error in {agent_key} agent: {exc}",
            "error_code": 500,
        }

    statuses[agent_key] = "completed"
    return {
        output_field: output,
        "agent_statuses": statuses,
    }
