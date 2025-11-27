"""Verifier agent: validates alignment between answer and cited references."""

import json
import re
from typing import Literal, Optional

from langchain_ollama import ChatOllama

from src.config import config


class VerifierAgent:
    """Agent that verifies if an answer is properly grounded in the cited sources."""

    def __init__(self):
        """Initialize the verifier agent."""
        self.llm = ChatOllama(
            base_url=config.ollama_base_url,
            model=config.verifier_model,
            temperature=config.verifier_temperature,
        )

    def verify_answer(
        self, user_query: str, answer: str, search_results: list
    ) -> tuple[Literal["MISALIGNED", "ACCEPTABLE", "GOOD", "N/A"], str]:
        """
        Verify if the answer is properly aligned with the cited references.

        Args:
            user_query: The user's original question
            answer: The compiled answer to verify
            search_results: List of SearchResult objects that were used

        Returns:
            A tuple of (category, reasoning) where:
            - category: "MISALIGNED", "ACCEPTABLE", "GOOD", or "N/A"
            - reasoning: Brief explanation of the assessment
        """
        # Format the source context
        context = self._format_sources_context(search_results)

        user_message = f"""USER QUESTION: {user_query}

SOURCE MATERIALS:
{context}

ANSWER TO VERIFY:
{answer}"""

        messages = [
            {"role": "system", "content": config.verifier_system_prompt},
            {"role": "user", "content": user_message},
        ]

        try:
            response = self.llm.invoke(messages)
            response_text = (
                response.content if hasattr(response, "content") else str(response)
            )

            # Extract JSON from response
            verification_data = self._extract_json_verification(response_text)

            if verification_data and "category" in verification_data:
                category = verification_data["category"].upper()
                # Validate category
                if category in ["MISALIGNED", "ACCEPTABLE", "GOOD", "N/A"]:
                    reasoning = verification_data.get("reasoning", "")
                    return category, reasoning
                else:
                    print(
                        f"  Warning: Invalid category '{category}', defaulting to N/A"
                    )
                    return "N/A", verification_data.get("reasoning", "Invalid category")
            else:
                print(
                    f"  Warning: Could not parse verification from response: {response_text}"
                )
                return "N/A", "Could not parse verification result"

        except Exception as e:
            print(f"  Error verifying answer: {e}")
            return "N/A", f"Error: {str(e)}"

    def _format_sources_context(self, search_results: list) -> str:
        """Format search results into a context string for verification."""
        context_parts = []

        for idx, result in enumerate(search_results, 1):
            context_parts.append(f"=== Source {idx} ===")
            context_parts.append(f"Title: {result.title}")
            context_parts.append(f"URL: {result.url}")

            if result.content:
                # Limit content length for verification
                content = result.content[:3000]
                context_parts.append(f"\nContent:\n{content}")
            else:
                context_parts.append(f"\nSnippet:\n{result.snippet}")

            context_parts.append("")  # Empty line between sources

        return "\n".join(context_parts)

    def _extract_json_verification(self, text: str) -> Optional[dict]:
        """
        Extract JSON verification object from text.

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
        json_pattern = r'\{[^{}]*"category"[^{}]*\}'
        matches = re.findall(json_pattern, text, re.DOTALL)

        for match in matches:
            try:
                return json.loads(match)
            except json.JSONDecodeError:
                continue

        return None
