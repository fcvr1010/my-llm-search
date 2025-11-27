"""Answer compiler agent: synthesizes search results into a comprehensive answer."""

from typing import Iterator

from langchain_ollama import ChatOllama

from src.config import config


class AnswerCompilerAgent:
    """Agent that compiles search results into a final answer."""

    def __init__(self):
        """Initialize the answer compiler agent."""
        self.llm = ChatOllama(
            base_url=config.ollama_base_url,
            model=config.answer_compiler_model,
            temperature=config.answer_compiler_temperature,
        )

    def _format_search_context(self, search_results: list) -> str:
        """Format search results into context string with clear source numbering."""
        context_parts = []

        for idx, result in enumerate(search_results, 1):
            context_parts.append(f"=== Source {idx} ===")
            context_parts.append(f"Title: {result.title}")
            context_parts.append(f"URL: {result.url}")

            if result.content:
                context_parts.append(f"\nContent:\n{result.content}")
            else:
                context_parts.append(f"\nSnippet:\n{result.snippet}")

            context_parts.append("")  # Empty line between sources

        return "\n".join(context_parts)

    def _format_sources_list(self, search_results: list) -> str:
        """Format a sources reference list."""
        sources = []
        sources.append("\n\n---\n\nSources:")
        for idx, result in enumerate(search_results, 1):
            score_info = (
                f" (relevance: {result.relevance_score:.2f})"
                if result.relevance_score > 0
                else ""
            )
            sources.append(f"[{idx}] {result.title}{score_info}")
            sources.append(f"    {result.url}")
        return "\n".join(sources)

    def compile_answer_stream(
        self, user_query: str, search_results: list
    ) -> Iterator[str]:
        """
        Compile search results into a comprehensive answer (streaming).

        Args:
            user_query: The user's original question
            search_results: List of SearchResult objects with fetched content

        Yields:
            Chunks of the answer as they are generated, followed by sources list
        """
        context = self._format_search_context(search_results)

        user_message = f"""CONTEXT: {context}

QUESTION: {user_query}"""

        messages = [
            {"role": "system", "content": config.answer_compiler_system_prompt},
            {"role": "user", "content": user_message},
        ]

        # Stream the answer from the LLM
        for chunk in self.llm.stream(messages):
            if hasattr(chunk, "content") and chunk.content:
                yield chunk.content

        # Append the sources list at the end
        yield self._format_sources_list(search_results)

    def answer_directly_stream(self, user_query: str) -> Iterator[str]:
        """
        Answer a query directly without search results (streaming).

        Args:
            user_query: The user's question

        Yields:
            Chunks of the answer as they are generated
        """
        messages = [
            {
                "role": "system",
                "content": "You are a helpful assistant. Answer the user's question directly and comprehensively.",
            },
            {"role": "user", "content": user_query},
        ]

        for chunk in self.llm.stream(messages):
            if hasattr(chunk, "content") and chunk.content:
                yield chunk.content
