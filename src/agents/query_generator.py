"""Query generator agent: converts user questions into search queries."""

import json

from langchain_ollama import ChatOllama

from src.config import config
from src.ui import ui
from src.utils import extract_json_from_text


class QueryGeneratorAgent:
    """Agent that generates search queries from user questions."""

    def __init__(self):
        """Initialize the query generator agent."""
        self.llm = ChatOllama(
            base_url=config.ollama_base_url,
            model=config.query_generator_model,
            temperature=config.query_generator_temperature,
        )

    def generate_queries(self, user_query: str) -> list[str]:
        """
        Generate search queries from a user question.

        Args:
            user_query: The user's original question

        Returns:
            List of search query strings
        """
        messages = [
            {"role": "system", "content": config.query_generator_system_prompt},
            {"role": "user", "content": user_query},
        ]

        response = self.llm.invoke(messages)
        content = response.content.strip()

        # Try to parse as JSON
        try:
            queries = json.loads(content)
            if isinstance(queries, list):
                return [str(q) for q in queries]
        except json.JSONDecodeError:
            pass

        # Try to extract JSON from text
        queries = extract_json_from_text(content)
        if queries and isinstance(queries, list):
            return [str(q) for q in queries]

        # Fallback: use the original query
        ui.add_warning(f"Could not parse web queries from: {content}")
        return [user_query]
