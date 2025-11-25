"""Router agent: decides whether to use search or answer directly."""

from langchain_ollama import ChatOllama

from src.config import config


class RouterAgent:
    """Agent that routes queries to either search or direct answer."""

    def __init__(self, model_name: str = None):
        """Initialize the router agent."""
        self.llm = ChatOllama(
            base_url=config.ollama_base_url,
            model=model_name or config.ollama_model,
            temperature=0.1,  # Low temperature for more deterministic routing
        )

    def route(self, query: str) -> str:
        """
        Decide whether to route to search or direct answer.

        Args:
            query: User's input query

        Returns:
            "SEARCH" or "DIRECT"
        """
        messages = [
            {"role": "system", "content": config.router_system_prompt},
            {"role": "user", "content": query},
        ]

        response = self.llm.invoke(messages)
        decision = response.content.strip().upper()

        # Ensure we only return valid values
        if "SEARCH" in decision:
            return "SEARCH"
        elif "DIRECT" in decision:
            return "DIRECT"
        else:
            # Default to search if unclear
            print(f"Warning: Unclear routing decision: {decision}, defaulting to SEARCH")
            return "SEARCH"
