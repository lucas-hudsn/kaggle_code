"""Terminal UI with rich for Kaggle Code Agent."""

import sys
from datetime import datetime, timedelta
from typing import Optional

from rich.console import Console
from rich.layout import Layout
from rich.live import Live
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, BarColumn, TextColumn, TimeElapsedColumn
from rich.syntax import Syntax
from rich.table import Table
from rich.text import Text

console = Console()

NEON_GREEN = "#00ff9f"
NEON_MAGENTA = "#ff00ff"
NEON_CYAN = "#00d4ff"
DARK_BG = "#0a0a0a"
ERROR_RED = "#ff3366"


class AgentConsole:
    def __init__(self):
        self.console = Console()
        self.start_time = datetime.now()

    def print_header(self):
        logo = """
 ██████╗ ███████╗███████╗██╗     ██╗███╗   ██╗███████╗
██╔═══██╗██╔════╝██╔════╝██║     ██║████╗  ██║██╔════╝
██║   ██║█████╗  █████╗  ██║     ██║██╔██╗ ██║█████╗  
██║   ██║██╔══╝  ██╔══╝  ██║     ██║██║╚██╗██║██╔══╝  
╚██████╔╝██║     ██║     ███████╗██║██║ ╚████║███████╗
 ╚═════╝ ╚═╝     ╚═╝     ╚══════╝╚═╝╚═╝  ╚═══╝╚══════╝
        """
        self.console.print(f"[bold {NEON_CYAN}]{logo}[/]")
        self.console.print(
            f"[bold {NEON_GREEN}]KAGGLE CODE AGENT v1.0[/] [dim]-- Ralph Wiggum Edition --[/]\n"
        )

    def print_tools(self, tools: list[str]):
        tools_str = " | ".join([f"[bold {NEON_CYAN}]{t}[/]" for t in tools])
        self.console.print(f"🔧 [bold]Tools:[/] {tools_str}\n")

    def print_prompt(self, prompt: str):
        panel = Panel(
            prompt[:500] + "..." if len(prompt) > 500 else prompt,
            title="📋 Current Prompt",
            border_style=NEON_GREEN,
            expand=False,
        )
        self.console.print(panel)

    def print_status(self, iteration: int, tokens: int, mode: str = "Ralph Wiggum Loop"):
        elapsed = datetime.now() - self.start_time
        self.console.print(
            f"[bold]📊 Mode:[/] {mode} | [bold]Iter:[/] {iteration} | [bold]Tokens:[/] {tokens:,}"
        )

    def print_action(self, action: str, tool: str):
        icon = {
            "bash": "💻",
            "python": "🐍",
            "kaggle": "🏆",
            "jupyter": "📓",
            "webfetch": "🌐",
            "codesearch": "🔍",
            "websearch": "🔎",
        }.get(tool, "⚡")
        self.console.print(f"{icon} [bold]{tool}:[/] {action}")

    def print_result(self, result: str, success: bool = True):
        color = NEON_GREEN if success else ERROR_RED
        style = f"[{color}]"
        if len(result) > 1000:
            result = result[:1000] + "\n... [truncated]"
        self.console.print(f"{style}│ {result}[/{color}]")

    def print_thinking(self, thought: str):
        self.console.print(f"[dim]🤔 Thinking...[/] {thought[:200]}")

    def print_error(self, error: str):
        self.console.print(f"[bold {ERROR_RED}]❌ Error:[/] {error}")

    def print_success(self, message: str):
        self.console.print(f"[bold {NEON_GREEN}]✓ {message}[/]")

    def print_warning(self, message: str):
        self.console.print(f"[bold {NEON_MAGENTA}]⚠ {message}[/]")

    def print_completion(self, promise: str):
        self.console.print(f"\n[bold {NEON_GREEN}]🎯 {promise}[/]\n")

    def print_progress(self, current: int, total: int, label: str):
        percent = int(current / total * 100)
        bar_len = 30
        filled = int(bar_len * current / total)
        bar = "█" * filled + "░" * (bar_len - filled)
        gradient = "".join(
            NEON_GREEN if i < filled * 0.6 else NEON_CYAN if i < filled * 0.9 else NEON_MAGENTA
            for i in range(bar_len)
        )
        self.console.print(f"[{gradient}]{bar}[/{gradient}] {percent}% - {label}")

    def print_cost(self, cost: float, time_limit: Optional[timedelta] = None):
        elapsed = datetime.now() - self.start_time
        if time_limit:
            self.console.print(
                f"[bold]⏱ Running for[/] {self._format_delta(elapsed)} [bold]ETA:[/] [bold ${NEON_GREEN}]${cost:.2f}[/]"
            )
        else:
            self.console.print(
                f"[bold]⏱ Running for[/] {self._format_delta(elapsed)} [bold]Cost:[/] [bold ${NEON_GREEN}]${cost:.2f}[/]"
            )

    def _format_delta(self, delta: timedelta) -> str:
        hours = int(delta.total_seconds() // 3600)
        minutes = int((delta.total_seconds() % 3600) // 60)
        seconds = int(delta.total_seconds() % 60)
        if hours > 0:
            return f"{hours}h {minutes}m"
        return f"{minutes}m {seconds}s"

    def print_state(self, state: dict):
        table = Table(title="📦 Project State", border_style=NEON_CYAN)
        table.add_column("Key", style=NEON_GREEN)
        table.add_column("Value", style="white")
        for key, value in state.items():
            table.add_row(key, str(value))
        self.console.print(table)

    def print_iteration_log(self, iteration: int, summary: str):
        self.console.print(f"\n[bold {NEON_CYAN}]─── Iteration {iteration} ───[/]")
        self.console.print(f"{summary}\n")

    def print_comp_details(self, details: dict):
        table = Table(title="🏆 Competition Details", border_style=NEON_GREEN)
        table.add_column("Field", style=NEON_CYAN)
        table.add_column("Value", style="white")
        for key, value in details.items():
            table.add_row(key, str(value)[:50])
        self.console.print(table)

    def print_hf_results(self, results: list[dict]):
        table = Table(title="🤗 HuggingFace Results", border_style=NEON_MAGENTA)
        table.add_column("Model", style=NEON_CYAN)
        table.add_column("Downloads", style=NEON_GREEN)
        table.add_column("Task", style="white")
        for r in results[:10]:
            table.add_row(r.get("name", ""), str(r.get("downloads", "")), r.get("task", ""))
        self.console.print(table)


agent_console = AgentConsole()
