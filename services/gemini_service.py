import os
import time
from google import genai
from google.genai import errors

DEFAULT_MODEL = "gemini-2.5-flash"
MAX_SERVER_RETRIES = 2
RETRY_DELAY_SECONDS = 1.5


class GeminiConfigError(Exception):
    """Raised when the Gemini API key is missing or invalid."""


class GeminiRateLimitError(Exception):
    """Raised when Gemini API rate limits or quotas are exceeded."""


class GeminiServiceError(Exception):
    """Raised for other Gemini API communication failures."""


def generate_text(prompt: str) -> str:
    """Send a prompt to Gemini and return the generated text response."""
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key or api_key == "your-gemini-api-key-here":
        raise GeminiConfigError(
            "GEMINI_API_KEY is not configured. Add a valid key to your .env file."
        )

    client = genai.Client(api_key=api_key)
    last_server_error = None

    for attempt in range(MAX_SERVER_RETRIES + 1):
        try:
            response = client.models.generate_content(
                model=DEFAULT_MODEL,
                contents=prompt,
            )
            break
        except errors.ClientError as exc:
            msg_lower = str(exc).lower()
            if exc.code == 429 or "quota" in msg_lower or "rate" in msg_lower or "resource_exhausted" in msg_lower:
                raise GeminiRateLimitError(
                    "Gemini API rate limit or quota exceeded. Please wait and try again."
                ) from exc
            if exc.code in (401, 403) or "api_key" in msg_lower or "api key" in msg_lower:
                raise GeminiConfigError(
                    "Invalid Gemini API key. Please check GEMINI_API_KEY in your .env file."
                ) from exc
            raise GeminiServiceError(
                "Gemini API rejected the request. Please verify your input and try again."
            ) from exc
        except errors.ServerError as exc:
            last_server_error = exc
            if attempt < MAX_SERVER_RETRIES:
                time.sleep(RETRY_DELAY_SECONDS * (attempt + 1))
                continue
            raise GeminiServiceError(
                "Gemini service is temporarily unavailable. Please try again shortly."
            ) from last_server_error
        except errors.APIError as exc:
            raise GeminiServiceError(
                "An error occurred while communicating with the Gemini API."
            ) from exc

    text = (response.text or "").strip()
    if not text:
        raise GeminiServiceError("Gemini returned an empty response. Please try again.")

    return text
