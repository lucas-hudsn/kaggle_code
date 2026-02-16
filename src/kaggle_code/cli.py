"""Main CLI for Kaggle Code Agent."""

import os
from pathlib import Path
from typing import Optional

import typer
from rich.console import Console

from .config import load_config, save_config, Config
from .loop import run_ralph_loop
from .orchestrator import Orchestrator, create_orchestrator
from .state import AgentState, init_project
from .tools import scrape_competition_details, search_huggingface, tool_registry
from .ui import agent_console

app = typer.Typer(
    name="kaggle-code",
    help="Autonomous Kaggle CLI coding agent with Ralph Wiggum loops",
    add_completion=False,
)

console = Console()


@app.command()
def init(
    competition: Optional[str] = typer.Option(
        None, "--competition", "-c", help="Kaggle competition name"
    ),
    prompt: str = typer.Option("", "--prompt", "-p", help="Initial task prompt"),
    directory: Path = typer.Option(Path.cwd(), "--dir", "-d", help="Project directory"),
):
    """Initialize a new Kaggle Code Agent project."""
    agent_console.print_header()

    if not prompt:
        prompt = "Build a competitive model for the Kaggle competition."

    agent_console.print_success(f"Initializing project in {directory}")

    init_project(directory, competition=competition, prompt=prompt)

    agent_console.print_success("Project initialized!")
    agent_console.print_warning(f"Edit {directory}/PROMPT.md to define your task")
    agent_console.print_warning(f"Run 'kaggle-code run' to start the Ralph Wiggum loop")


@app.command()
def run(
    prompt: Optional[str] = typer.Argument(
        None, help="Task prompt (reads PROMPT.md if not provided)"
    ),
    max_iterations: int = typer.Option(100, "--max-iterations", "-i", help="Maximum iterations"),
    max_tokens: int = typer.Option(1000000, "--max-tokens", "-t", help="Maximum tokens"),
    max_time: int = typer.Option(120, "--max-time", help="Maximum time in minutes"),
    max_cost: float = typer.Option(100.0, "--max-cost", help="Maximum cost in USD"),
    mock: bool = typer.Option(False, "--mock", help="Use mock model (no API calls)"),
    project_dir: Path = typer.Option(Path.cwd(), "--project-dir", help="Project directory"),
):
    """Run the Ralph Wiggum loop."""
    if prompt:
        state = AgentState(project_dir)
        state.write_prompt(prompt)

    success = run_ralph_loop(
        project_dir=project_dir,
        max_iterations=max_iterations,
        max_tokens=max_tokens,
        max_time_minutes=max_time,
        max_cost=max_cost,
        use_mock=mock,
        verbose=True,
    )

    raise typer.Exit(code=0 if success else 1)


@app.command()
def agent(
    task: str = typer.Argument(..., help="Task for the agent"),
    subagent: Optional[str] = typer.Option(None, "--subagent", "-s", help="Use specific subagent"),
    mock: bool = typer.Option(False, "--mock", help="Use mock model"),
    project_dir: Path = typer.Option(Path.cwd(), "--project-dir", help="Project directory"),
):
    """Run a single agent task (no loop)."""
    orchestrator = create_orchestrator(use_mock=mock)

    agent_console.print_header()

    if subagent:
        agent_console.print_warning(f"Running subagent: {subagent}")
        response = orchestrator.spawn_subagent(subagent, task)
    else:
        response = orchestrator.run_agent(task)

    if response.thinking:
        agent_console.print_thinking(response.thinking)

    for action in response.actions:
        agent_console.print_action(action.args, action.tool)
        agent_console.print_result(action.result[:500], action.success)

    if response.promise:
        agent_console.print_completion(response.promise)


@app.command()
def status(
    project_dir: Path = typer.Option(Path.cwd(), "--project-dir", help="Project directory"),
):
    """Show current project state."""
    state = AgentState(project_dir)

    agent_console.print_header()

    context = state.get_context()
    agent_console.print_state(context)

    history = state.get_history_summary(5)
    if history:
        agent_console.console.print("\n[bold]Recent History:[/]")
        for h in history:
            agent_console.console.print(f"  Iter {h['iteration']}: {h['summary'][:80]}")


@app.command()
def comp(
    competition: str = typer.Argument(..., help="Competition name (e.g., 'titanic')"),
    project_dir: Path = typer.Option(Path.cwd(), "--project-dir", help="Project directory"),
):
    """Fetch and display competition details."""
    agent_console.print_header()
    agent_console.console.print(f"[bold]Fetching details for:[/] {competition}")

    details = scrape_competition_details(competition)

    agent_console.print_comp_details(details)

    comp_file = project_dir / "comp_details.md"
    content = f"# {competition}\n\n" + "\n".join(f"- {k}: {v}" for k, v in details.items())
    comp_file.write_text(content)
    agent_console.print_success(f"Saved to {comp_file}")


@app.command()
def notebook(
    operation: str = typer.Argument(..., help="Operation: create, run, list"),
    name: str = typer.Option("notebook.ipynb", "--name", "-n", help="Notebook name"),
    code: str = typer.Option("", "--code", "-c", help="Code to add"),
    project_dir: Path = typer.Option(Path.cwd(), "--project-dir", help="Project directory"),
):
    """Manage Jupyter notebooks."""
    result = tool_registry.jupyter(operation, name, code, project_dir)

    if result.success:
        agent_console.print_success(result.output)
    else:
        agent_console.print_error(result.error)
        raise typer.Exit(code=1)


@app.command()
def hf(
    query: str = typer.Argument(..., help="Search query"),
    task: str = typer.Option("text-generation", "--task", "-t", help="ML task"),
):
    """Search HuggingFace models."""
    agent_console.print_header()
    agent_console.console.print(f"[bold]Searching HuggingFace for:[/] {query}")

    results = search_huggingface(query, task)

    agent_console.print_hf_results(results)


@app.command()
def tools():
    """List available tools."""
    agent_console.print_header()
    agent_console.print_tools(tool_registry.list_tools())


@app.command()
def version():
    """Show version info."""
    from . import __version__

    agent_console.console.print(
        f"[bold {agent_console.NEON_CYAN}]Kaggle Code Agent v{__version__}[/]"
    )


def main():
    app()


if __name__ == "__main__":
    main()
