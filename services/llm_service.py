import os
import time
from openai import (
    APIConnectionError,
    APIError,
    APIStatusError,
    APITimeoutError,
    AuthenticationError,
    OpenAI,
    RateLimitError,
)

GROQ_BASE_URL = "https://api.groq.com/openai/v1"
DEFAULT_GROQ_MODEL = "openai/gpt-oss-120b"
MAX_SERVER_RETRIES = 2
RETRY_DELAY_SECONDS = 1.5


class LLMConfigError(Exception):
    """Raised when the Groq API key is missing or invalid."""


class LLMRateLimitError(Exception):
    """Raised when Groq API rate limits or quotas are exceeded."""


class LLMServiceError(Exception):
    """Raised for other Groq API communication failures."""


def generate_text(prompt: str) -> str:
    """Send a prompt to Groq (via OpenAI SDK) and return the generated text."""
    api_key = os.getenv("GROQ_API_KEY", "").strip()
    if not api_key or api_key == "your_groq_api_key":
        raise LLMConfigError(
            "GROQ_API_KEY is not configured. Add a valid key to your .env file."
        )

    model = os.getenv("GROQ_MODEL", DEFAULT_GROQ_MODEL).strip() or DEFAULT_GROQ_MODEL
    client = OpenAI(api_key=api_key, base_url=GROQ_BASE_URL)

    for attempt in range(MAX_SERVER_RETRIES + 1):
        try:
            response = client.chat.completions.create(
                model=model,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.3,
            )
            break
        except AuthenticationError as exc:
            raise LLMConfigError(
                "Invalid Groq API key. Please check GROQ_API_KEY in your .env file."
            ) from exc
        except RateLimitError as exc:
            raise LLMRateLimitError(
                "Groq API rate limit or quota exceeded. Please wait and try again."
            ) from exc
        except (APIConnectionError, APITimeoutError) as exc:
            if attempt < MAX_SERVER_RETRIES:
                time.sleep(RETRY_DELAY_SECONDS * (attempt + 1))
                continue
            raise LLMServiceError(
                "Unable to reach Groq API. Please check your connection and try again."
            ) from exc
        except APIStatusError as exc:
            if exc.status_code >= 500 and attempt < MAX_SERVER_RETRIES:
                time.sleep(RETRY_DELAY_SECONDS * (attempt + 1))
                continue
            if exc.status_code == 413:
                raise LLMRateLimitError(
                    "Groq request exceeded token/size limits. Please try again or use Quick depth."
                ) from exc
            if exc.status_code == 400 or exc.status_code == 404:
                raise LLMServiceError(
                    f"Groq API rejected the request (check GROQ_MODEL='{model}')."
                ) from exc
            raise LLMServiceError(
                f"Groq service error (HTTP {exc.status_code}). Please try again shortly."
            ) from exc
        except APIError as exc:
            raise LLMServiceError(
                "An error occurred while communicating with the Groq API."
            ) from exc

    if not response.choices:
        raise LLMServiceError("Groq returned an empty response. Please try again.")

    text = (response.choices[0].message.content or "").strip()
    if not text:
        raise LLMServiceError("Groq returned an empty response. Please try again.")

    return text
