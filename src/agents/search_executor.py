"""Search executor agent: executes searches and fetches relevant results."""

import random
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Optional

import requests

from src.config import config
from src.utils import count_tokens, fetch_page_content, truncate_to_token_limit


class SearchResult:
    """Represents a search result with fetched content."""

    def __init__(
        self,
        title: str,
        url: str,
        snippet: str,
        content: Optional[str] = None,
        relevance_score: float = 0.0,
    ):
        self.title = title
        self.url = url
        self.snippet = snippet
        self.content = content
        self.relevance_score = relevance_score

    def __repr__(self):
        return f"SearchResult(title={self.title!r}, url={self.url!r}, score={self.relevance_score:.2f})"


class SearchExecutorAgent:
    """Agent that executes searches and fetches promising results."""

    def __init__(self, evaluator_agent=None):
        """
        Initialize the search executor agent.

        Args:
            evaluator_agent: Optional ContentEvaluatorAgent for scoring relevance
        """
        self.evaluator = evaluator_agent

    def search_searxng(self, query: str) -> list[dict]:
        """
        Execute a search query on SearXNG.

        Args:
            query: The search query

        Returns:
            List of search result dictionaries
        """
        search_url = f"{config.searxng_base_url}/search"

        params = {
            "q": query,
            "format": "json",
            "language": "en",
        }

        headers = {
            "User-Agent": "Mozilla/5.0 (X11; Linux x86_64; rv:120.0) Gecko/20100101 Firefox/120.0",
            "Accept": "application/json, text/javascript, */*; q=0.01",
            "Accept-Language": "en-US,en;q=0.5",
            "DNT": "1",
            "Connection": "keep-alive",
            "Referer": config.searxng_base_url,
        }

        try:
            response = requests.get(search_url, params=params, headers=headers, timeout=10)
            response.raise_for_status()
            data = response.json()

            results = data.get("results", [])
            unresponsive = data.get("unresponsive_engines", [])

            # Report unresponsive engines (subtle)
            if unresponsive and not results:
                # Only show if we got no results (then it's actually important)
                from src.ui import ui
                ui.print_info(f"⚠ {len(unresponsive)} search engines unresponsive for '{query}'")

            return results

        except requests.exceptions.RequestException as e:
            from src.ui import ui
            ui.print_info(f"✗ Error querying SearXNG for '{query}': {e}")
            return []

    def execute_searches(self, queries: list[str], user_query: str = "", live_display=None) -> tuple[list[SearchResult], int]:
        """
        Execute multiple search queries and fetch content from top results.
        Fetches content in parallel, evaluates relevance, and ranks results.

        Args:
            queries: List of search queries
            user_query: Original user query (for relevance evaluation)
            live_display: Optional LiveSearchDisplay for real-time updates

        Returns:
            Tuple of (results list, excluded count) where:
            - results: List of SearchResult objects with fetched content, sorted by relevance
            - excluded: Number of results excluded due to low relevance
        """
        all_results = []
        seen_urls = set()

        # Execute all searches
        for idx, query in enumerate(queries):
            # Add delay between queries to avoid rate limiting (except for first query)
            if idx > 0:
                delay = random.uniform(*config.search_query_delay)
                if not live_display:
                    print(f"  Waiting {delay:.1f}s before next query...")
                time.sleep(delay)

            if not live_display:
                print(f"Searching for: {query}")
            results = self.search_searxng(query)

            for result in results[: config.searxng_max_results]:
                url = result.get("url", "")

                # Skip duplicates
                if url in seen_urls:
                    continue
                seen_urls.add(url)

                search_result = SearchResult(
                    title=result.get("title", ""),
                    url=url,
                    snippet=result.get("content", ""),
                )
                all_results.append(search_result)

        # Check if we got any results
        if not all_results:
            if not live_display:
                print("\n⚠ No search results were collected from any query.")
                print("  This may be due to:")
                print("  - SearXNG engines being rate-limited or blocked")
                print("  - Network connectivity issues")
                print("  - No matching results for the queries")
            return [], 0

        # Fetch content from top results in parallel
        results_to_fetch = all_results[: config.max_search_results_to_fetch]

        # Add all results to live display first
        if live_display:
            for idx, result in enumerate(results_to_fetch, 1):
                live_display.add_result(idx, result.url)

        results_with_content = []
        with ThreadPoolExecutor(max_workers=5) as executor:
            # Submit all fetch tasks
            future_to_result = {
                executor.submit(self._fetch_and_prepare, result, live_display): result
                for result in results_to_fetch
            }

            # Collect results as they complete
            for future in as_completed(future_to_result):
                result = future_to_result[future]
                try:
                    fetched_result = future.result()
                    if fetched_result and fetched_result.content:
                        results_with_content.append(fetched_result)
                except Exception:
                    if live_display:
                        live_display.update_fetch_complete(result.url, success=False)
                    # Silent failure - the table shows ✗ Failed status

        if not live_display:
            print(f"[Parallel Fetch] Successfully fetched {len(results_with_content)} pages")

        # Track excluded results
        excluded_count = 0

        # Evaluate relevance if evaluator is available
        if self.evaluator and user_query and results_with_content:
            for result in results_with_content:
                if live_display:
                    live_display.update_evaluation_start(result.url)

                score, reasoning = self.evaluator.evaluate_relevance(
                    user_query, result.content, result.title
                )
                result.relevance_score = score

                # Mark as excluded if below threshold
                excluded = score < config.min_relevance_threshold

                if live_display:
                    live_display.update_evaluation_complete(result.url, score, reasoning, excluded=excluded)
                else:
                    print(f"Evaluating: {result.title}")

            # Filter out results below threshold
            original_count = len(results_with_content)
            results_with_content = [r for r in results_with_content if r.relevance_score >= config.min_relevance_threshold]
            excluded_count = original_count - len(results_with_content)

            if excluded_count > 0 and not live_display:
                print(f"[Content Evaluator] Excluded {excluded_count} low-relevance results (< {config.min_relevance_threshold})")

            # Sort by relevance score (highest first)
            results_with_content.sort(key=lambda r: r.relevance_score, reverse=True)

        # Apply token limits to the ranked results
        total_tokens = 0
        final_results = []

        for result in results_with_content:
            content_tokens = count_tokens(result.content)

            # If adding this would exceed limit, truncate it
            if total_tokens + content_tokens > config.max_context_tokens:
                remaining_tokens = config.max_context_tokens - total_tokens
                if remaining_tokens > 100:  # Only add if we have reasonable space
                    result.content = truncate_to_token_limit(result.content, remaining_tokens)
                    content_tokens = count_tokens(result.content)
                else:
                    break

            total_tokens += content_tokens
            final_results.append(result)

            if total_tokens >= config.max_context_tokens:
                break

        return final_results, excluded_count

    def _fetch_and_prepare(self, result: SearchResult, live_display=None) -> Optional[SearchResult]:
        """
        Fetch content for a single search result.

        Args:
            result: SearchResult to fetch content for
            live_display: Optional LiveSearchDisplay for real-time updates

        Returns:
            SearchResult with content or None if fetch failed
        """
        if not live_display:
            print(f"  Fetching: {result.url}")

        content = fetch_page_content(result.url)

        if content:
            result.content = content
            content_tokens = count_tokens(content)

            if live_display:
                live_display.update_fetch_complete(result.url, success=True, tokens=content_tokens)
            else:
                print(f"  Fetched {result.url} ({content_tokens} tokens)")

            return result
        else:
            if live_display:
                live_display.update_fetch_complete(result.url, success=False)

        return None
