"""State management for Kaggle Code Agent."""

import json
from datetime import datetime
from pathlib import Path
from typing import Any, Optional


class AgentState:
    def __init__(self, project_dir: Optional[Path] = None):
        self.project_dir = project_dir or Path.cwd()
        self.state_file = self.project_dir / "state.json"
        self.history_dir = self.project_dir / "history"
        self.artifacts_dir = self.project_dir / "artifacts"
        self._state = self._load()

    def _load(self) -> dict:
        if self.state_file.exists():
            with open(self.state_file) as f:
                return json.load(f)
        return {
            "iteration": 0,
            "total_tokens": 0,
            "total_cost": 0.0,
            "start_time": datetime.now().isoformat(),
            "last_score": None,
            "last_action": None,
            "completed": False,
            "errors": [],
            "artifacts": [],
        }

    def _save(self):
        with open(self.state_file, "w") as f:
            json.dump(self._state, f, indent=2)

    @property
    def iteration(self) -> int:
        return self._state.get("iteration", 0)

    @iteration.setter
    def iteration(self, value: int):
        self._state["iteration"] = value
        self._save()

    def increment_iteration(self):
        self._state["iteration"] = self.iteration + 1
        self._save()

    @property
    def total_tokens(self) -> int:
        return self._state.get("total_tokens", 0)

    def add_tokens(self, tokens: int):
        self._state["total_tokens"] = self.total_tokens + tokens
        self._save()

    @property
    def total_cost(self) -> float:
        return self._state.get("total_cost", 0.0)

    def add_cost(self, cost: float):
        self._state["total_cost"] = self.total_cost + cost
        self._save()

    @property
    def last_score(self) -> Optional[float]:
        return self._state.get("last_score")

    @last_score.setter
    def last_score(self, score: Optional[float]):
        self._state["last_score"] = score
        self._save()

    @property
    def last_action(self) -> Optional[str]:
        return self._state.get("last_action")

    @last_action.setter
    def last_action(self, action: str):
        self._state["last_action"] = action
        self._save()

    @property
    def completed(self) -> bool:
        return self._state.get("completed", False)

    @completed.setter
    def completed(self, value: bool):
        self._state["completed"] = value
        self._save()

    def add_error(self, error: str):
        self._state.setdefault("errors", []).append(
            {
                "iteration": self.iteration,
                "error": error,
                "timestamp": datetime.now().isoformat(),
            }
        )
        self._save()

    def add_artifact(self, name: str, path: str):
        self._state.setdefault("artifacts", []).append(
            {
                "name": name,
                "path": path,
                "iteration": self.iteration,
                "timestamp": datetime.now().isoformat(),
            }
        )
        self._save()

    def get_context(self) -> dict:
        return {
            "iteration": self.iteration,
            "total_tokens": self.total_tokens,
            "total_cost": self.total_cost,
            "last_score": self.last_score,
            "last_action": self.last_action,
            "errors": self._state.get("errors", [])[-5:],
            "artifacts": self._state.get("artifacts", [])[-10:],
        }

    def log_iteration(self, summary: str, actions: list[dict], result: str):
        self.history_dir.mkdir(exist_ok=True)
        log_file = self.history_dir / f"iter_{self.iteration:04d}.json"
        with open(log_file, "w") as f:
            json.dump(
                {
                    "iteration": self.iteration,
                    "summary": summary,
                    "actions": actions,
                    "result": result,
                    "timestamp": datetime.now().isoformat(),
                },
                f,
                indent=2,
            )

    def read_prompt(self) -> str:
        prompt_file = self.project_dir / "PROMPT.md"
        if prompt_file.exists():
            return prompt_file.read_text()
        return ""

    def write_prompt(self, prompt: str):
        prompt_file = self.project_dir / "PROMPT.md"
        prompt_file.write_text(prompt)

    def get_history_summary(self, last_n: int = 5) -> list[dict]:
        if not self.history_dir.exists():
            return []
        logs = sorted(self.history_dir.glob("iter_*.json"))
        summaries = []
        for log_file in logs[-last_n:]:
            with open(log_file) as f:
                data = json.load(f)
                summaries.append(
                    {
                        "iteration": data["iteration"],
                        "summary": data["summary"],
                        "result": data["result"][:200] if data.get("result") else "",
                    }
                )
        return summaries


def init_project(project_dir: Path, competition: Optional[str] = None, prompt: str = ""):
    project_dir.mkdir(exist_ok=True)
    (project_dir / "data").mkdir(exist_ok=True)
    (project_dir / "output").mkdir(exist_ok=True)
    (project_dir / "artifacts").mkdir(exist_ok=True)
    (project_dir / "history").mkdir(exist_ok=True)

    if not (project_dir / "PROMPT.md").exists():
        (project_dir / "PROMPT.md").write_text(
            prompt or "Build a model for the Kaggle competition."
        )

    state = AgentState(project_dir)
    state._save()

    return state
