#!/usr/bin/env python3
"""
Example script to query a local SearXNG instance.

SearXNG is a privacy-respecting metasearch engine.
This example assumes SearXNG is running locally on http://localhost:8080
"""

from typing import Optional

import requests


def search_searxng(
    query: str,
    base_url: str = "http://localhost:8080",
    format: str = "json",
    language: str = "en",
    categories: Optional[str] = None,
    engines: Optional[str] = None,
    time_range: Optional[str] = None,
) -> dict:
    """
    Query a local SearXNG instance.

    Args:
        query: Search query string
        base_url: Base URL of the SearXNG instance
        format: Response format (json, csv, rss)
        language: Language code (e.g., 'en', 'es', 'fr')
        categories: Comma-separated categories (e.g., 'general', 'images', 'videos')
        engines: Comma-separated engine names
        time_range: Time range filter (e.g., 'day', 'week', 'month', 'year')

    Returns:
        dict: JSON response from SearXNG
    """
    search_url = f"{base_url}/search"

    params = {
        "q": query,
        "format": format,
        "language": language,
    }

    # Add optional parameters if provided
    if categories:
        params["categories"] = categories
    if engines:
        params["engines"] = engines
    if time_range:
        params["time_range"] = time_range

    # Headers to mimic a real browser request
    # SearXNG blocks requests without proper User-Agent to prevent bot abuse
    headers = {
        "User-Agent": "Mozilla/5.0 (X11; Linux x86_64; rv:120.0) "
        "Gecko/20100101 Firefox/120.0",
        "Accept": "application/json, text/javascript, */*; q=0.01",
        "Accept-Language": "en-US,en;q=0.5",
        "Accept-Encoding": "gzip, deflate",
        "DNT": "1",
        "Connection": "keep-alive",
        "Referer": base_url,
    }

    try:
        response = requests.get(search_url, params=params, headers=headers, timeout=10)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        print(f"Error querying SearXNG: {e}")
        return {}


def print_results(results: dict, max_results: int = 10):
    """Pretty print search results."""
    if not results:
        print("No results found or error occurred.")
        return

    print(f"\nQuery: {results.get('query', 'N/A')}")
    print(f"Number of results: {results.get('number_of_results', 0)}")
    print("-" * 80)

    search_results = results.get("results", [])
    for idx, result in enumerate(search_results[:max_results], 1):
        print(f"\n{idx}. {result.get('title', 'No title')}")
        print(f"   URL: {result.get('url', 'N/A')}")
        print(f"   Engine: {result.get('engine', 'N/A')}")

        content = result.get("content", "")
        if content:
            # Truncate long content
            content = content[:200] + "..." if len(content) > 200 else content
            print(f"   Content: {content}")


def main():
    """Example usage of SearXNG queries."""

    print("=" * 80)
    print("SearXNG Local Instance Query Example")
    print("=" * 80)

    print("\n[Example 1] Basic search for 'Python programming'")
    results = search_searxng("Python programming")
    print_results(results, max_results=5)


if __name__ == "__main__":
    main()
