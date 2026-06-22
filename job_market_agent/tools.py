"""Web search tool used by the researcher agent.

Tavily is used because it's purpose-built for LLM agents (clean JSON results,
generous free tier) rather than scraping raw search engine HTML.
Sign up for a free key at https://tavily.com
"""

import os
from langchain_tavily import TavilySearch


def get_search_tool(max_results: int = 4):
    if not os.environ.get("TAVILY_API_KEY"):
        raise RuntimeError(
            "TAVILY_API_KEY is not set. Add it to your .env file. "
            "Get a free key at https://tavily.com"
        )
    return TavilySearch(max_results=max_results, search_depth="basic")
