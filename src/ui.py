"""Rich-based UI components for the search workflow."""

import time
from contextlib import contextmanager
from typing import Iterator

from rich.console import Console
from rich.live import Live
from rich.markdown import Markdown
from rich.panel import Panel
from rich.progress import BarColumn, Progress, SpinnerColumn, TextColumn
from rich.spinner import Spinner
from rich.status import Status
from rich.style import Style
from rich.table import Table
from rich.text import Text

# Global console instance
console = Console()


class SearchUI:
    """UI manager for the search workflow using Rich."""

    def __init__(self):
        self.console = console

    def add_info(self, text: str):
        """Add an info message and display it immediately."""
        self.console.print(f"[bright_black]ℹ {text}[/bright_black]", justify="right")

    def add_warning(self, text: str):
        """Add a warning message and display it immediately."""
        self.console.print(f"[bright_black]⚠ {text}[/bright_black]", justify="right")

    def add_error(self, text: str):
        """Add an error message and display it immediately."""
        self.console.print(f"[bright_black]✗ {text}[/bright_black]", justify="right")

    def print_header(self, text: str):
        """Print a styled header."""
        self.console.print()
        self.console.rule(f"[bold cyan]{text}[/bold cyan]", style="cyan")
        self.console.print()

    def print_query(self, query: str):
        """Print the user's query in a styled panel."""
        self.console.print(
            Panel(
                Text(query, style="bold white"),
                title="[bold cyan]Query[/bold cyan]",
                border_style="cyan",
            )
        )

    def print_search_queries(self, queries: list[str]):
        """Print generated search queries."""
        table = Table(
            title="Generated Search Queries", show_header=False, border_style="blue"
        )
        table.add_column("Query", style="cyan")

        for i, query in enumerate(queries, 1):
            table.add_row(f"{i}. {query}")

        self.console.print(table)

    def print_search_results_summary(self, count: int, excluded: int = 0):
        """Print summary of search results."""
        if excluded > 0:
            self.console.print(
                f"✓ [bold green]Using {count} relevant results[/bold green] [dim]({excluded} excluded due to low relevance)[/dim]"
            )
        else:
            self.console.print(
                f"✓ [bold green]Retrieved {count} search results with content[/bold green]"
            )

    def print_error(self, message: str):
        """Print an error message."""
        self.console.print(f"[bold red]Error:[/bold red] {message}")

    def print_info(self, message: str):
        """Print an info message."""
        self.console.print(f"[dim]{message}[/dim]")

    @contextmanager
    def status(self, message: str, spinner: str = "dots"):
        """Context manager for displaying a status spinner."""
        with self.console.status(f"[bold cyan]{message}[/bold cyan]", spinner=spinner):
            yield

    def stream_answer(self, chunks: Iterator[str]) -> str:
        """
        Stream answer chunks with live rendering.

        Args:
            chunks: Iterator of answer chunks

        Returns:
            Complete answer string
        """
        self.console.print()

        answer_text = ""
        for chunk in chunks:
            answer_text += chunk
            self.console.print(chunk, end="", markup=False)

        self.console.print("\n")
        return answer_text

    def print_verification_result(self, category: str, reasoning: str):
        """Print the verification result with color coding."""
        # Icon and color mapping
        icon_map = {
            "GOOD": "✓",
            "ACCEPTABLE": "⚠",
            "MISALIGNED": "✗",
            "N/A": "—",
        }

        color_map = {
            "GOOD": "green",
            "ACCEPTABLE": "yellow",
            "MISALIGNED": "red",
            "N/A": "bright_black",
        }

        icon = icon_map.get(category, "?")
        color = color_map.get(category, "bright_black")

        self.console.print()
        self.console.print(
            Text.assemble(
                (f"{icon} ", color),
                ("Verification: ", "dim"),
                (category, color),
            ),
            justify="right",
        )

        # Print reasoning in gray below
        if reasoning:
            self.console.print(
                Text(reasoning, style="bright_black"),
                justify="right",
            )

    def print_goodbye(self):
        """Print a goodbye message."""
        self.console.print("\n[bold cyan]Goodbye![/bold cyan]")

    def print_welcome(self):
        """Print a welcome message for interactive mode."""
        self.console.print(
            Panel(
                "[bold white]Interactive Search Mode[/bold white]\n\n"
                "Type your queries and get AI-powered answers with web search.\n"
                "Commands: [cyan]exit[/cyan], [cyan]quit[/cyan], [cyan]q[/cyan] to exit | [cyan]clear[/cyan], [cyan]cls[/cyan] to clear screen\n\n"
                "[dim]Use arrow keys to navigate, up/down for history[/dim]",
                title="[bold cyan]Welcome[/bold cyan]",
                border_style="cyan",
            )
        )

    def get_input(self, prompt: str = "Query: ", history=None) -> str:
        """
        Get user input with line editing and history support.

        Args:
            prompt: The prompt to display
            history: Optional InMemoryHistory object for command history

        Returns:
            User input string
        """
        from prompt_toolkit import prompt as pt_prompt
        from prompt_toolkit.formatted_text import HTML
        from prompt_toolkit.history import InMemoryHistory
        from prompt_toolkit.styles import Style as PTStyle

        # Create history if not provided
        if history is None:
            history = InMemoryHistory()

        # Style for the prompt
        style = PTStyle.from_dict(
            {
                "prompt": "#00d7ff bold",  # Cyan
            }
        )

        # Get input with prompt_toolkit
        return pt_prompt(
            HTML(f"<prompt>{prompt}</prompt>"),
            style=style,
            history=history,
            enable_history_search=True,
        )


class LiveSearchDisplay:
    """Live-updating display for search result fetching and evaluation."""

    def __init__(self, queries: list[str]):
        """
        Initialize the live search display.

        Args:
            queries: List of search queries being executed
        """
        self.queries = queries
        self.query_results = {
            query: [] for query in queries
        }  # query -> list of result dicts
        self.url_to_query = {}  # url -> query (for reverse lookup)
        self.live = None

    def add_result(self, query: str, url: str):
        """
        Add a new result to track under a specific query.

        Args:
            query: The search query this result belongs to
            url: The URL of the result
        """
        self.url_to_query[url] = query
        self.query_results[query].append(
            {
                "url": url,
                "status": "fetching",
                "tokens": 0,
                "score": None,
                "reasoning": "",
            }
        )
        self._update_display()

    def update_fetch_complete(self, url: str, success: bool, tokens: int = 0):
        """Update result after fetch completes."""
        query = self.url_to_query.get(url)
        if not query:
            return

        for result in self.query_results[query]:
            if result["url"] == url:
                if success:
                    result["status"] = "evaluating"
                    result["tokens"] = tokens
                else:
                    result["status"] = "failed"
                self._update_display()
                break

    def update_evaluation_start(self, url: str):
        """Mark result as being evaluated."""
        query = self.url_to_query.get(url)
        if not query:
            return

        for result in self.query_results[query]:
            if result["url"] == url:
                result["status"] = "evaluating"
                self._update_display()
                break

    def update_evaluation_complete(
        self, url: str, score: float, reasoning: str = "", excluded: bool = False
    ):
        """Update result after evaluation completes."""
        query = self.url_to_query.get(url)
        if not query:
            return

        for result in self.query_results[query]:
            if result["url"] == url:
                result["status"] = "excluded" if excluded else "done"
                result["score"] = score
                result["reasoning"] = reasoning
                self._update_display()
                break

    def _update_display(self):
        """Rebuild the display with current results."""
        from rich.console import Group
        from rich.table import Table

        # Build display for each query
        query_displays = []

        for i, query in enumerate(self.queries, 1):
            results = self.query_results[query]

            # Query header with spinner if any results are still processing
            has_pending = any(
                r["status"] in ["fetching", "evaluating"] for r in results
            )

            if has_pending:
                # Use a small table to combine spinner and text
                query_table = Table.grid(padding=0)
                query_table.add_column(width=2)
                query_table.add_column()
                spinner = Spinner("dots", style="cyan")
                query_text = Text.assemble(
                    (f"{i}. ", "dim"),
                    (query, "bold cyan"),
                )
                query_table.add_row(spinner, query_text)
                query_displays.append(query_table)
            else:
                query_line = Text.assemble(
                    ("✓ ", "green"),
                    (f"{i}. ", "dim"),
                    (query, "bold cyan"),
                )
                query_displays.append(query_line)

            # Display results under this query
            for result in results:
                url = result["url"]
                status = result["status"]
                tokens = result["tokens"]
                score = result["score"]

                # Build status indicator
                if status == "fetching":
                    status_icon = "⏳"
                    status_text = "fetching..."
                    status_style = "dim"
                    style = "dim"
                elif status == "evaluating":
                    status_icon = "🤔"
                    status_text = f"evaluating ({tokens:,} tokens)"
                    status_style = "yellow"
                    style = "yellow"
                elif status == "done":
                    status_icon = "✓"
                    # Color code score - build as proper styled text
                    if score >= 0.7:
                        score_style = "green"
                    elif score >= 0.4:
                        score_style = "yellow"
                    else:
                        score_style = "red"
                    # Build status text without markup
                    status_text = (
                        f"estimated relevance: {score:.2f} ({tokens:,} tokens)"
                    )
                    status_style = score_style
                    style = "green"
                elif status == "excluded":
                    status_icon = "✗"
                    status_text = f"excluded (estimated relevance: {score:.2f})"
                    status_style = "red"
                    style = "dim"
                else:  # failed
                    status_icon = "✗"
                    status_text = "failed to fetch"
                    status_style = "red"
                    style = "red"

                # Truncate URL for display
                display_url = url if len(url) <= 70 else url[:67] + "..."

                result_line = Text.assemble(
                    ("   ", ""),
                    (status_icon, style),
                    (" ", ""),
                    (display_url, "cyan" if status == "done" else "dim cyan"),
                    (" [", "dim"),
                    (status_text, status_style),
                    ("]", "dim"),
                )

                query_displays.append(result_line)

            # Add spacing between queries
            if i < len(self.queries):
                query_displays.append(Text(""))

        # Group all displays together
        display_group = Group(*query_displays)

        # Update live display if active
        if self.live:
            self.live.update(display_group)

    @contextmanager
    def live_display(self):
        """Context manager for live display."""
        # Create initial display
        from rich.console import Group
        from rich.table import Table

        initial_displays = []
        for i, query in enumerate(self.queries, 1):
            # Use a small table to combine spinner and text
            query_table = Table.grid(padding=0)
            query_table.add_column(width=2)
            query_table.add_column()
            spinner = Spinner("dots", style="cyan")
            query_text = Text.assemble(
                (f"{i}. ", "dim"),
                (query, "bold cyan"),
            )
            query_table.add_row(spinner, query_text)
            initial_displays.append(query_table)
            if i < len(self.queries):
                initial_displays.append(Text(""))

        initial_group = Group(*initial_displays)

        with Live(
            initial_group, refresh_per_second=10, console=console, transient=False
        ) as live:
            self.live = live
            try:
                yield self
            finally:
                self.live = None


class QueryTimer:
    """Simple timer for tracking query execution time."""

    def __init__(self):
        """Initialize the timer."""
        self.start_time = None
        self.end_time = None

    def start(self):
        """Start the timer."""
        self.start_time = time.time()
        self.end_time = None

    def stop(self):
        """Stop the timer and print the final time."""
        if self.start_time is not None and self.end_time is None:
            self.end_time = time.time()
            elapsed = self.end_time - self.start_time
            formatted_time = self._format_time(elapsed)
            console.print()  # Add space before timer output
            console.print()  # Add space before timer output
            console.print(
                Text.assemble(
                    ("⏱️  ", ""),
                    ("Answer generated in: ", "dim"),
                    (formatted_time, "dim"),
                ),
                justify="right",
            )

    def _get_elapsed_time(self) -> float:
        """Get elapsed time in seconds."""
        if self.start_time is None:
            return 0.0
        if self.end_time is not None:
            return self.end_time - self.start_time
        return time.time() - self.start_time

    def _format_time(self, seconds: float) -> str:
        """Format time in a human-readable way."""
        if seconds < 60:
            return f"{seconds:.1f}s"
        minutes = int(seconds // 60)
        remaining_seconds = seconds % 60
        return f"{minutes}m {remaining_seconds:.1f}s"


# Global UI instance
ui = SearchUI()
