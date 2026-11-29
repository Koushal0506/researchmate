import os
from tavily import TavilyClient

DEPTH_SEARCH_CONFIG = {
    "quick": {"max_results": 3, "search_depth": "basic"},
    "standard": {"max_results": 5, "search_depth": "basic"},
    "detailed": {"max_results": 8, "search_depth": "advanced"},
}


class TavilyConfigError(Exception):
    """Raised when the Tavily API key is missing or invalid."""


class TavilyRateLimitError(Exception):
    """Raised when Tavily API rate limits or monthly quotas are exceeded."""


class TavilyServiceError(Exception):
    """Raised for other Tavily search failures."""


def search_web(topic: str, depth: str = "standard") -> list[dict]:
    """Search the web via Tavily and return deduplicated source dicts."""
    api_key = os.getenv("TAVILY_API_KEY", "").strip()
    if not api_key or api_key == "your-tavily-api-key-here":
        raise TavilyConfigError(
            "TAVILY_API_KEY is not configured. Add a valid key to your .env file."
        )

    config = DEPTH_SEARCH_CONFIG.get(depth, DEPTH_SEARCH_CONFIG["standard"])

    try:
        client = TavilyClient(api_key=api_key)
        response = client.search(
            query=topic,
            max_results=config["max_results"],
            search_depth=config["search_depth"],
        )
    except Exception as exc:
        msg = str(exc).lower()
        if "401" in msg or "unauthorized" in msg or "invalid api key" in msg or "api key" in msg:
            raise TavilyConfigError(
                "Invalid Tavily API key. Please check TAVILY_API_KEY in your .env file."
            ) from exc
        if "429" in msg or "rate limit" in msg or "usage limit" in msg or "quota" in msg:
            raise TavilyRateLimitError(
                "Tavily API rate limit or quota exceeded. Please try again later."
            ) from exc
        raise TavilyServiceError(
            "Unable to fetch web search results from Tavily. Please try again."
        ) from exc

    raw_results = response.get("results", []) if isinstance(response, dict) else []
    seen_urls = set()
    sources = []

    for item in raw_results:
        url = (item.get("url") or "").strip()
        title = (item.get("title") or "Untitled Source").strip()
        content = (item.get("content") or "").strip()

        if not url or not content:
            continue

        normalized_url = url.rstrip("/").lower()
        if normalized_url in seen_urls:
            continue
        seen_urls.add(normalized_url)

        sources.append({
            "title": title,
            "url": url,
            "content": content,
        })

    if not sources:
        raise TavilyServiceError(
            "No usable web sources were found for this topic. Try rephrasing your query."
        )

    return sources


def format_sources_for_prompt(sources: list[dict]) -> str:
    """Format collected sources into a numbered text block for agent prompts."""
    if not sources:
        return "No external sources available."

    blocks = []
    for idx, src in enumerate(sources, start=1):
        blocks.append(
            f"[{idx}] {src.get('title', 'Untitled')}\n"
            f"URL: {src.get('url', '')}\n"
            f"Content: {src.get('content', '')}"
        )
    return "\n\n".join(blocks)
