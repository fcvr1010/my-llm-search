#!/usr/bin/env python3
"""
Main entry point for the agentic LLM search system.

This script demonstrates the complete workflow:
1. Router agent decides whether to search or answer directly
2. If search: Query generator creates search queries
3. Search executor fetches results from SearXNG
4. Answer compiler synthesizes the final answer (streamed)
"""

import argparse
import sys

from src.ui import ui
from src.workflow.graph import SearchWorkflow


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Agentic LLM search system with web search capabilities"
    )
    parser.add_argument(
        "query",
        nargs="*",
        help="The query to process (or use -i for interactive mode)",
    )
    parser.add_argument(
        "-i",
        "--interactive",
        action="store_true",
        help="Run in interactive mode",
    )
    parser.add_argument(
        "-m",
        "--model",
        default=None,
        help="Ollama model to use (default: from config)",
    )

    args = parser.parse_args()

    # Initialize the workflow
    with ui.status("Initializing search workflow..."):
        workflow = SearchWorkflow(model_name=args.model)
    ui.print_info("✓ Workflow ready!")

    if args.interactive:
        # Interactive mode
        ui.print_welcome()
        ui.console.print()

        while True:
            try:
                query = ui.console.input("[bold cyan]Query:[/bold cyan] ").strip()
                if query.lower() in ["exit", "quit", "q"]:
                    ui.print_goodbye()
                    break

                if not query:
                    continue

                ui.console.print()
                ui.print_query(query)
                ui.stream_answer(workflow.run(query))

            except KeyboardInterrupt:
                ui.print_goodbye()
                break
            except Exception as e:
                ui.print_error(str(e))
                import traceback

                traceback.print_exc()

    else:
        # Single query mode
        if not args.query:
            parser.print_help()
            sys.exit(1)

        query = " ".join(args.query)
        ui.console.print()
        ui.print_query(query)
        ui.stream_answer(workflow.run(query))


if __name__ == "__main__":
    main()
