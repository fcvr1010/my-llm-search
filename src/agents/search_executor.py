"""Search executor agent: executes searches and fetches relevant results."""

import random
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Optional

import requests

from src.agents.content_evaluator import ContentEvaluatorAgent
from src.config import config
from src.ui import LiveSearchDisplay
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
        content_tokens: int = 0,
    ):
        self.title = title
        self.url = url
        self.snippet = snippet
        self.content = content
        self.relevance_score = relevance_score
        self.content_tokens = content_tokens

    def __repr__(self):
        return f"SearchResult(title={self.title!r}, url={self.url!r}, score={self.relevance_score:.2f})"


class SearchExecutorAgent:
    """Agent that executes searches and fetches promising results."""

    def __init__(self, evaluator_agent: ContentEvaluatorAgent):
        """
        Initialize the search executor agent.

        Args:
            evaluator_agent: ContentEvaluatorAgent for scoring relevance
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
            response = requests.get(
                search_url, params=params, headers=headers, timeout=10
            )
            response.raise_for_status()
            data = response.json()

            results = data.get("results", [])
            unresponsive = data.get("unresponsive_engines", [])

            # Report unresponsive engines (subtle)
            if unresponsive and not results:
                # Only show if we got no results (then it's actually important)
                from src.ui import ui

                ui.add_warning(
                    f"{len(unresponsive)} search engines unresponsive for '{query}'"
                )

            return results

        except requests.exceptions.RequestException as e:
            from src.ui import ui

            ui.add_error(f"Error querying SearXNG for '{query}': {e}")
            return []

    def execute_searches(
        self, queries: list[str], user_query: str, live_display: LiveSearchDisplay
    ) -> tuple[list[SearchResult], int]:
        """
        Execute multiple search queries and fetch content from top results.
        Fetches content in parallel, evaluates relevance, and ranks results.

        Args:
            queries: List of search queries
            user_query: Original user query (for relevance evaluation)
            live_display: LiveSearchDisplay for real-time updates

        Returns:
            Tuple of (results list, excluded count) where:
            - results: List of SearchResult objects with fetched content, sorted by relevance
            - excluded: Number of results excluded due to low relevance
        """
        all_results = []
        seen_urls = set()
        url_to_query = {}  # Track which query each URL came from

        # Execute all searches
        for idx, query in enumerate(queries):
            # Add delay between queries to avoid rate limiting (except for first query)
            if idx > 0:
                delay = random.uniform(*config.search_query_delay)
                time.sleep(delay)

            results = self.search_searxng(query)

            for result in results[: config.searxng_max_results_per_query]:
                url = result.get("url", "")

                # Skip duplicates
                if url in seen_urls:
                    continue
                seen_urls.add(url)
                url_to_query[url] = query  # Track which query this came from

                search_result = SearchResult(
                    title=result.get("title", ""),
                    url=url,
                    snippet=result.get("content", ""),
                )
                all_results.append(search_result)

                # Add to live display immediately when found
                live_display.add_result(query, url)

        # Check if we got any results
        if not all_results:
            return [], 0

        # Fetch and score all results in parallel
        results_with_content = []
        excluded_count = 0

        with ThreadPoolExecutor(max_workers=config.fetch_parallelism) as executor:
            # Submit all fetch+score tasks
            future_to_result = {
                executor.submit(
                    self._fetch_and_score, result, user_query, live_display
                ): result
                for result in all_results
            }

            # Collect results as they complete
            for future in as_completed(future_to_result):
                result = future_to_result[future]
                try:
                    fetched_result, excluded = future.result()
                    if excluded:
                        excluded_count += 1
                    if fetched_result and fetched_result.content:
                        results_with_content.append(fetched_result)
                except Exception:
                    live_display.update_fetch_complete(result.url, success=False)

        # Sort by relevance score (highest first) and keep top results
        results_with_content.sort(key=lambda r: r.relevance_score, reverse=True)
        results_with_content = results_with_content[: config.max_search_results_to_use]

        # Apply token limits to the ranked results
        total_tokens = 0
        final_results = []

        for result in results_with_content:
            content_tokens = result.content_tokens

            # If adding this would exceed limit, truncate it
            if total_tokens + content_tokens > config.max_context_tokens:
                remaining_tokens = config.max_context_tokens - total_tokens
                if remaining_tokens > 100:  # Only add if we have reasonable space
                    result.content = truncate_to_token_limit(
                        result.content, remaining_tokens
                    )
                    result.content_tokens = count_tokens(result.content)
                    content_tokens = result.content_tokens
                else:
                    break

            total_tokens += content_tokens
            final_results.append(result)

            if total_tokens >= config.max_context_tokens:
                break

        return final_results, excluded_count

    def _fetch_and_score(
        self, result: SearchResult, user_query: str, live_display: LiveSearchDisplay
    ) -> tuple[Optional[SearchResult], bool]:
        """
        Fetch content for a single search result and score its relevance.

        Args:
            result: SearchResult to fetch content for
            user_query: Original user query (for relevance evaluation)
            live_display: LiveSearchDisplay for real-time updates

        Returns:
            Tuple of (SearchResult with content and score or None if fetch failed, excluded flag)
        """
        content = fetch_page_content(result.url)
        if not content:
            live_display.update_fetch_complete(result.url, success=False)
            return None, False

        result.content = content
        result.content_tokens = count_tokens(content)

        live_display.update_fetch_complete(
            result.url, success=True, tokens=result.content_tokens
        )

        # Evaluate relevance if evaluator is available
        live_display.update_evaluation_start(result.url)

        score, reasoning = self.evaluator.evaluate_relevance(
            user_query,
            result.content[0 : config.max_words_for_content_evaluation],
            result.title,
        )
        result.relevance_score = score

        # Mark as excluded if below threshold
        excluded = score < config.min_relevance_threshold

        live_display.update_evaluation_complete(
            result.url, score, reasoning, excluded=excluded
        )

        return result, excluded
