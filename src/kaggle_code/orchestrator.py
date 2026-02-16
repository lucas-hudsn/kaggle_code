"""Orchestrator and subagent system for Kaggle Code Agent."""

import re
from dataclasses import dataclass, field
from typing import Any, Callable, Optional

from .config import DEFAULT_SYSTEM_PROMPT
from .context import ContextManager
from .model import get_model, MinimaxModel
from .state import AgentState
from .tools import ToolRegistry


@dataclass
class AgentAction:
    tool: str
    args: str
    result: str = ""
    success: bool = True

    def __str__(self) -> str:
        return f"{self.tool}: {self.args} -> {'✓' if self.success else '✗'}"


@dataclass
class AgentResponse:
    thinking: str = ""
    actions: list[AgentAction] = field(default_factory=list)
    promise: Optional[str] = None
    raw_content: str = ""

    @classmethod
    def parse(cls, content: str) -> "AgentResponse":
        response = cls("", raw_content=content)

        thinking_match = re.search(r"<thinking>(.*?)</thinking>", content, re.DOTALL)
        if thinking_match:
            response.thinking = thinking_match.group(1).strip()

        promise_match = re.search(r"<promise>(.*?)</promise>", content, re.DOTALL)
        if promise_match:
            response.promise = promise_match.group(1).strip()

        action_pattern = r"<action>(\w+):\s*(.*?)</action>"
        for match in re.finditer(action_pattern, content, re.DOTALL):
            tool = match.group(1).strip()
            args = match.group(2).strip()
            response.actions.append(AgentAction(tool=tool, args=args))

        result_pattern = r"<result>(.*?)</result>"
        for match in re.finditer(result_pattern, content, re.DOTALL):
            if response.actions:
                response.actions[-1].result = match.group(1).strip()

        return response


class SubAgent:
    def __init__(self, name: str, role: str, instructions: str, tools: list[str]):
        self.name = name
        self.role = role
        self.instructions = instructions
        self.tools = tools

    def get_system_prompt(self) -> str:
        return f"""You are {self.name}, a specialized {self.role}.

{self.instructions}

Available tools: {", ".join(self.tools)}

Execute your task and report results.
"""


class Orchestrator:
    SUBAGENTS = {
        "data_engineer": SubAgent(
            name="Data Engineer",
            role="data processing specialist",
            instructions="Focus on data loading, cleaning, preprocessing, and feature engineering.",
            tools=["bash", "python", "kaggle"],
        ),
        "model_trainer": SubAgent(
            name="Model Trainer",
            role="ML model training specialist",
            instructions="Focus on model training, hyperparameter tuning, and evaluation.",
            tools=["bash", "python", "jupyter"],
        ),
        "feature_engineer": SubAgent(
            name="Feature Engineer",
            role="feature engineering specialist",
            instructions="Focus on creating features, feature selection, and feature importance analysis.",
            tools=["bash", "python"],
        ),
        "evaluator": SubAgent(
            name="Evaluator",
            role="model evaluation specialist",
            instructions="Focus on evaluating models, cross-validation, and interpreting results.",
            tools=["bash", "python", "kaggle"],
        ),
    }

    def __init__(
        self,
        model: Optional[Any] = None,
        tools: Optional[ToolRegistry] = None,
        state: Optional[AgentState] = None,
        context: Optional[ContextManager] = None,
        use_mock: bool = False,
    ):
        self.model = model or get_model(use_mock=use_mock)
        self.tools = tools or ToolRegistry()
        self.state = state
        self.context = context

    def run_agent(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        max_iterations: int = 10,
    ) -> AgentResponse:
        system = system_prompt or DEFAULT_SYSTEM_PROMPT

        messages = [{"role": "user", "content": prompt}]

        response = self.model.chat(messages, system_prompt=system)

        content = response["choices"][0]["message"]["content"]

        agent_response = AgentResponse.parse(content)

        return agent_response

    def run_with_tools(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        max_actions: int = 5,
    ) -> AgentResponse:
        system = system_prompt or DEFAULT_SYSTEM_PROMPT

        messages = [{"role": "user", "content": prompt}]

        agent_response = AgentResponse()

        iteration = 0
        while iteration < max_actions:
            response = self.model.chat(messages, system_prompt=system)

            content = response["choices"][0]["message"]["content"]
            agent_response = AgentResponse.parse(content)

            messages.append({"role": "assistant", "content": content})

            if agent_response.promise:
                return agent_response

            for action in agent_response.actions:
                result = self.tools.execute(action.tool, action.args)
                action.result = result.content
                action.success = result.success

                result_msg = f"<result>{result.content}</result>"
                messages.append({"role": "user", "content": result_msg})

            if not agent_response.actions:
                break

            iteration += 1

        return agent_response

    def spawn_subagent(
        self,
        subagent_name: str,
        task: str,
    ) -> AgentResponse:
        if subagent_name not in self.SUBAGENTS:
            raise ValueError(f"Unknown subagent: {subagent_name}")

        subagent = self.SUBAGENTS[subagent_name]

        return self.run_agent(
            prompt=task,
            system_prompt=subagent.get_system_prompt(),
        )

    def coordinate(
        self,
        main_task: str,
        subagent_tasks: dict[str, str],
    ) -> dict[str, AgentResponse]:
        results = {}

        main_response = self.run_agent(main_task)
        results["main"] = main_response

        for name, task in subagent_tasks.items():
            results[name] = self.spawn_subagent(name, task)

        return results

    def execute_plan(self, response: AgentResponse) -> list[AgentAction]:
        executed = []

        for action in response.actions:
            result = self.tools.execute(action.tool, action.args)
            action.result = result.content
            action.success = result.success
            executed.append(action)

        return executed


def create_orchestrator(use_mock: bool = False, **model_kwargs) -> Orchestrator:
    model = get_model(use_mock=use_mock, **model_kwargs)
    return Orchestrator(model=model, use_mock=use_mock)
