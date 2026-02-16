"""Ralph Wiggum Loop engine for autonomous iteration."""

import os
import sys
import time
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Optional

from .config import DEFAULT_SYSTEM_PROMPT, Config, load_config
from .context import build_initial_context
from .model import get_model
from .orchestrator import AgentResponse, Orchestrator
from .state import AgentState
from .tools import ToolRegistry
from .ui import agent_console


@dataclass
class LoopConfig:
    max_iterations: int = 100
    max_tokens: int = 1000000
    max_time_minutes: int = 120
    max_cost: float = 100.0
    use_mock: bool = False
    verbose: bool = True


@dataclass
class LoopStats:
    iteration: int = 0
    total_tokens: int = 0
    total_cost: float = 0.0
    start_time: datetime = field(default_factory=datetime.now)
    actions_executed: int = 0
    errors: int = 0

    def elapsed(self) -> timedelta:
        return datetime.now() - self.start_time

    def elapsed_minutes(self) -> float:
        return self.elapsed().total_seconds() / 60


class RalphWiggumLoop:
    def __init__(
        self,
        project_dir: Path,
        config: Optional[LoopConfig] = None,
        model_config: Optional[Config] = None,
    ):
        self.project_dir = project_dir
        self.config = config or LoopConfig()
        self.model_config = model_config or load_config()

        self.state = AgentState(project_dir)
        self.tools = ToolRegistry()
        self.model = get_model(
            use_mock=self.config.use_mock,
            api_key=os.getenv("MINIMAX_API_KEY") or os.getenv("OPENAI_API_KEY"),
            model=self.model_config.model.model,
            base_url=self.model_config.model.base_url,
            max_tokens=self.model_config.model.max_tokens,
            temperature=self.model_config.model.temperature,
        )

        self.orchestrator = Orchestrator(
            model=self.model,
            tools=self.tools,
            state=self.state,
            use_mock=self.config.use_mock,
        )

        self.stats = LoopStats()
        self.running = False
        self.stop_reason: Optional[str] = None

    def prepare_context(self) -> Any:
        prompt = self.state.read_prompt()
        state_context = self.state.get_context()
        history_summary = self.state.get_history_summary()

        context = build_initial_context(
            system_prompt=DEFAULT_SYSTEM_PROMPT,
            prompt=prompt,
            state_context=state_context,
            history_summary=history_summary,
        )

        return context

    def check_limits(self) -> Optional[str]:
        if self.stats.iteration >= self.config.max_iterations:
            return f"Max iterations reached: {self.stats.iteration}"

        if self.stats.total_tokens >= self.config.max_tokens:
            return f"Max tokens reached: {self.stats.total_tokens}"

        if self.stats.total_cost >= self.config.max_cost:
            return f"Max cost reached: ${self.stats.total_cost:.2f}"

        if self.stats.elapsed_minutes() >= self.config.max_time_minutes:
            return f"Max time reached: {self.stats.elapsed_minutes():.1f} minutes"

        return None

    def execute_iteration(self, context: Any) -> AgentResponse:
        prompt = f"""Current Task: {self.state.read_prompt()}

Project State:
- Iteration: {self.stats.iteration}
- Total tokens used: {self.stats.total_tokens}
- Total cost: ${self.stats.total_cost:.2f}
- Time elapsed: {self.stats.elapsed_minutes():.1f} minutes

Recent History:
{chr(10).join([f"- {h['summary'][:100]}" for h in self.state.get_history_summary(3)])}

Execute the task and use tools as needed. Output <promise>COMPLETE</promise> when verified done.
"""
        response = self.orchestrator.run_with_tools(
            prompt=prompt,
            max_actions=3,
        )

        return response

    def handle_actions(self, response: AgentResponse) -> str:
        results = []

        for action in response.actions:
            agent_console.print_action(action.args, action.tool)

            result = self.tools.execute(action.tool, action.args)
            action.result = result.content
            action.success = result.success

            if result.success:
                agent_console.print_result(result.content[:500], success=True)
            else:
                agent_console.print_error(result.content[:200])
                self.stats.errors += 1

            results.append(
                {
                    "tool": action.tool,
                    "args": action.args,
                    "result": result.content[:500],
                    "success": action.success,
                }
            )

            self.stats.actions_executed += 1

        return "\n".join([str(r) for r in results])

    def log_iteration(self, response: AgentResponse, actions_result: str):
        summary = response.thinking[:200] if response.thinking else "No thinking recorded"

        self.state.log_iteration(
            summary=summary,
            actions=[
                {"tool": a.tool, "args": a.args, "result": a.result[:200], "success": a.success}
                for a in response.actions
            ],
            result=actions_result[:1000],
        )

    def should_stop(self, response: AgentResponse) -> bool:
        if response.promise and "COMPLETE" in response.promise:
            return True
        return False

    def run(self) -> bool:
        self.running = True

        agent_console.print_header()
        agent_console.print_tools(self.tools.list_tools())

        prompt = self.state.read_prompt()
        if prompt:
            agent_console.print_prompt(prompt)

        agent_console.print_status(self.stats.iteration, self.stats.total_tokens)

        while self.running:
            self.stats.iteration += 1
            self.state.increment_iteration()

            limit_reason = self.check_limits()
            if limit_reason:
                self.stop_reason = limit_reason
                agent_console.print_warning(f"Stopped: {limit_reason}")
                break

            agent_console.print_iteration_log(
                self.stats.iteration,
                f"Executing iteration {self.stats.iteration}/{self.config.max_iterations}",
            )

            try:
                context = self.prepare_context()

                response = self.execute_iteration(context)

                if response.thinking:
                    agent_console.print_thinking(response.thinking[:200])

                actions_result = self.handle_actions(response)

                self.log_iteration(response, actions_result)

                if response.promise:
                    agent_console.print_completion(response.promise)

                if self.should_stop(response):
                    self.state.completed = True
                    self.running = False
                    agent_console.print_success("Task completed!")
                    break

                if self.config.verbose:
                    cost = self.stats.total_cost + 0.01
                    agent_console.print_cost(cost)

            except KeyboardInterrupt:
                self.stop_reason = "Interrupted by user"
                agent_console.print_warning("Interrupted by user")
                break
            except Exception as e:
                self.stats.errors += 1
                agent_console.print_error(str(e))
                self.state.add_error(str(e))

                if self.stats.errors > 10:
                    self.stop_reason = "Too many errors"
                    break

        final_state = {
            "iteration": self.stats.iteration,
            "total_tokens": self.stats.total_tokens,
            "total_cost": self.stats.total_cost,
            "actions": self.stats.actions_executed,
            "errors": self.stats.errors,
            "completed": self.state.completed,
            "stop_reason": self.stop_reason,
        }

        agent_console.print_state(final_state)

        return self.state.completed


def run_ralph_loop(
    project_dir: Path,
    max_iterations: int = 100,
    max_tokens: int = 1000000,
    max_time_minutes: int = 120,
    max_cost: float = 100.0,
    use_mock: bool = False,
    verbose: bool = True,
) -> bool:
    config = LoopConfig(
        max_iterations=max_iterations,
        max_tokens=max_tokens,
        max_time_minutes=max_time_minutes,
        max_cost=max_cost,
        use_mock=use_mock,
        verbose=verbose,
    )

    loop = RalphWiggumLoop(project_dir, config=config)

    return loop.run()
