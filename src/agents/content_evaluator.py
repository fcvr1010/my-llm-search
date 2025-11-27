"""Content evaluator agent: scores search results based on relevance to user query."""

import json
import re
from typing import Optional

from langchain_ollama import ChatOllama

from src.config import config
from src.ui import ui


class ContentEvaluatorAgent:
    """Agent that evaluates the relevance of search result content to a user query."""

    def __init__(self):
        """Initialize the content evaluator agent."""
        self.llm = ChatOllama(
            base_url=config.ollama_base_url,
            model=config.content_evaluator_model,
            temperature=config.content_evaluator_temperature,
        )

    def evaluate_relevance(
        self, user_query: str, content: str, title: str
    ) -> tuple[float, str]:
        """
        Evaluate how relevant a piece of content is to answering the user's query.

        Args:
            user_query: The user's original question
            content: The fetched content to evaluate
            title: The title of the content source

        Returns:
            A tuple of (score, reasoning) where:
            - score: 0.0 to 1.0 (0.0 = irrelevant, 1.0 = directly answers)
            - reasoning: Brief explanation of the score
        """
        user_message = f"""USER QUESTION: {user_query}

SOURCE TITLE: {title}

SOURCE CONTENT:
{content[:2000]}"""

        messages = [
            {"role": "system", "content": config.content_evaluator_system_prompt},
            {"role": "user", "content": user_message},
        ]

        try:
            response = self.llm.invoke(messages)
            response_text = (
                response.content if hasattr(response, "content") else str(response)
            )

            # Extract JSON from response
            score_data = self._extract_json_score(response_text)

            if score_data and "score" in score_data:
                score = float(score_data["score"])
                # Clamp score between 0 and 1
                score = max(0.0, min(1.0, score))
                reasoning = score_data.get("reasoning", "")
                return score, reasoning
            else:
                ui.add_warning(f"Could not parse score from response: {response_text}")
                return 0.5, "Could not parse score"

        except Exception as e:
            ui.add_error(f"Error evaluating content: {e}")
            return 0.5, f"Error: {str(e)}"

    def _extract_json_score(self, text: str) -> Optional[dict]:
        """
        Extract JSON score object from text.

        Args:
            text: Text that might contain a JSON object

        Returns:
            Parsed JSON dict or None if not found
        """
        # Try to parse the entire response as JSON first
        try:
            return json.loads(text.strip())
        except json.JSONDecodeError:
            pass

        # Try to find JSON object in the text
        json_pattern = r'\{[^{}]*"score"[^{}]*\}'
        matches = re.findall(json_pattern, text, re.DOTALL)

        for match in matches:
            try:
                return json.loads(match)
            except json.JSONDecodeError:
                continue

        return None
