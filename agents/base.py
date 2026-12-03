from services.llm_service import (
    LLMConfigError,
    LLMRateLimitError,
    LLMServiceError,
    generate_text,
)


def execute_agent_step(state: dict, agent_key: str, output_field: str, prompt: str) -> dict:
    """Run a single agent prompt via the Groq LLM service and update shared state."""
    statuses = dict(state.get("agent_statuses", {}))

    if state.get("error"):
        return {"agent_statuses": statuses}

    try:
        output = generate_text(prompt)
    except LLMConfigError as exc:
        statuses[agent_key] = "failed"
        return {"agent_statuses": statuses, "error": str(exc), "error_code": 401}
    except LLMRateLimitError as exc:
        statuses[agent_key] = "failed"
        return {"agent_statuses": statuses, "error": str(exc), "error_code": 429}
    except LLMServiceError as exc:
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
