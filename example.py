#!/usr/bin/env python3
"""
Example usage of the agentic search workflow.

This demonstrates different types of queries and how the system handles them.
"""

from src.workflow.graph import SearchWorkflow


def run_examples():
    """Run example queries through the workflow."""
    workflow = SearchWorkflow()

    examples = [
        # Should route to SEARCH (current events)
        "What are the latest developments in AI in 2024?",
        # Should route to DIRECT (general knowledge)
        "Explain how a binary search algorithm works",
        # Should route to SEARCH (specific current info)
        "What is the current price of Bitcoin?",
        # Should route to DIRECT (conceptual)
        "What is the difference between supervised and unsupervised learning?",
    ]

    for query in examples:
        print("\n" + "=" * 80)
        print(f"QUERY: {query}")
        print("=" * 80)

        print("\n" + "-" * 80)
        print("ANSWER:")
        print("-" * 80 + "\n")

        for chunk in workflow.run(query):
            print(chunk, end="", flush=True)

        print("\n")

        # Wait for user to continue
        input("Press Enter to continue to next example...")


if __name__ == "__main__":
    run_examples()
