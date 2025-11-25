"""Rich-based UI components for the search workflow."""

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

    def print_router_decision(self, decision: str):
        """Print the router's decision."""
        style = "green" if decision == "SEARCH" else "yellow"
        icon = "🔍" if decision == "SEARCH" else "💡"
        self.console.print(
            f"{icon} [bold {style}]Router Decision:[/bold {style}] {decision}"
        )

    def print_search_queries(self, queries: list[str]):
        """Print generated search queries."""
        table = Table(title="Generated Search Queries", show_header=False, border_style="blue")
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
        self.console.rule("[bold green]Final Answer[/bold green]", style="green")
        self.console.print()

        answer_text = ""
        for chunk in chunks:
            answer_text += chunk
            self.console.print(chunk, end="", markup=False)

        self.console.print("\n")
        return answer_text

    def print_verification_result(self, category: str, reasoning: str):
        """Print the verification result with color coding."""
        # Color mapping
        color_map = {
            "GOOD": "green",
            "ACCEPTABLE": "yellow",
            "MISALIGNED": "red",
        }

        # Icon mapping
        icon_map = {
            "GOOD": "✓",
            "ACCEPTABLE": "⚠",
            "MISALIGNED": "✗",
        }

        color = color_map.get(category, "white")
        icon = icon_map.get(category, "?")

        self.console.print()
        self.console.print(
            Panel(
                f"[{color}]{icon} {category}[/{color}]\n\n{reasoning}",
                title=f"[bold {color}]Verification Result[/bold {color}]",
                border_style=color,
            )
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
                "Commands: [cyan]exit[/cyan], [cyan]quit[/cyan], [cyan]q[/cyan] to exit",
                title="[bold cyan]Welcome[/bold cyan]",
                border_style="cyan",
            )
        )


class LiveSearchDisplay:
    """Live-updating display for search result fetching and evaluation."""

    def __init__(self):
        self.table = Table(title="🌐 Fetching & Evaluating Search Results", expand=True)
        self.table.add_column("#", width=3, style="dim")
        self.table.add_column("URL", style="cyan", max_width=50)
        self.table.add_column("Status", width=12)
        self.table.add_column("Score", width=6, justify="right")
        self.table.add_column("Reasoning", style="dim")

        self.results = {}  # url -> {status, score, reasoning}
        self.live = None

    def add_result(self, idx: int, url: str):
        """Add a new result to track."""
        self.results[url] = {
            "idx": idx,
            "status": "⏳ Fetching",
            "score": "",
            "reasoning": "",
        }
        self._update_table()

    def update_fetch_complete(self, url: str, success: bool, tokens: int = 0):
        """Update result after fetch completes."""
        if url in self.results:
            if success:
                self.results[url]["status"] = f"✓ {tokens}tok"
            else:
                self.results[url]["status"] = "✗ Failed"
            self._update_table()

    def update_evaluation_start(self, url: str):
        """Mark result as being evaluated."""
        if url in self.results:
            self.results[url]["status"] = "🤔 Rating"
            self._update_table()

    def update_evaluation_complete(self, url: str, score: float, reasoning: str = "", excluded: bool = False):
        """Update result after evaluation completes."""
        if url in self.results:
            # Color code based on score
            if score >= 0.7:
                score_str = f"[green]{score:.2f}[/green]"
            elif score >= 0.4:
                score_str = f"[yellow]{score:.2f}[/yellow]"
            else:
                score_str = f"[red]{score:.2f}[/red]"

            if excluded:
                self.results[url]["status"] = "[dim]✗ Excluded[/dim]"
            else:
                self.results[url]["status"] = "✓ Done"

            self.results[url]["score"] = score_str
            self.results[url]["reasoning"] = reasoning[:60] + "..." if len(reasoning) > 60 else reasoning
            self._update_table()

    def _update_table(self):
        """Rebuild the table with current results."""
        # Create a new table (Rich tables are immutable)
        self.table = Table(title="🌐 Fetching & Evaluating Search Results", expand=True)
        self.table.add_column("#", width=3, style="dim")
        self.table.add_column("URL", style="cyan", max_width=50)
        self.table.add_column("Status", width=12)
        self.table.add_column("Score", width=6, justify="right")
        self.table.add_column("Reasoning", style="dim")

        # Sort by index
        sorted_results = sorted(self.results.items(), key=lambda x: x[1]["idx"])

        for url, data in sorted_results:
            # Truncate URL for display
            display_url = url if len(url) <= 50 else url[:47] + "..."

            self.table.add_row(
                str(data["idx"]),
                display_url,
                data["status"],
                data["score"],
                data["reasoning"],
            )

        # Update live display if active
        if self.live:
            self.live.update(self.table)

    @contextmanager
    def live_display(self):
        """Context manager for live display."""
        with Live(self.table, refresh_per_second=4, console=console) as live:
            self.live = live
            try:
                yield self
            finally:
                self.live = None

    def finalize(self):
        """Print final table (after live display ends)."""
        console.print(self.table)


# Global UI instance
ui = SearchUI()
