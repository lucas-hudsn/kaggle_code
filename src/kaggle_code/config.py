"""Configuration management for Kaggle Code Agent."""

import os
from pathlib import Path
from typing import Optional

import yaml
from pydantic import BaseModel
from pydantic_settings import BaseSettings


class ModelConfig(BaseModel):
    provider: str = "minimax"
    model: str = "minimax-2.5"
    api_key: Optional[str] = None
    base_url: str = "https://api.minimax.chat/v1"
    max_tokens: int = 32000
    temperature: float = 0.7


class LimitsConfig(BaseModel):
    max_iterations: int = 100
    max_tokens: int = 1000000
    max_time_minutes: int = 120
    max_cost: float = 100.0


class ProjectConfig(BaseModel):
    name: str = "kaggle-project"
    competition: Optional[str] = None
    data_dir: str = "data"
    output_dir: str = "output"
    artifacts_dir: str = "artifacts"


class Config(BaseSettings):
    model: ModelConfig = ModelConfig()
    limits: LimitsConfig = LimitsConfig()
    project: ProjectConfig = ProjectConfig()

    class Config:
        env_prefix = "KAGGLE_CODE_"


DEFAULT_SYSTEM_PROMPT = """You are an autonomous Kaggle coding agent with access to tools for:
- Executing bash commands and Python code
- Interacting with Kaggle CLI (competitions, submissions)
- Managing Jupyter notebooks
- Web scraping and research
- Searching code examples and documentation

## Ralph Wiggum Loop Protocol
1. Read current PROMPT.md for task definition
2. Examine state.json for context
3. Plan approach and execute
4. Write results to state.json
5. Output <promise>COMPLETE</promise> when task verified done
6. If not complete, continue iterating

## Tools Available
- bash: Run shell commands
- python: Execute Python in subprocess
- kaggle: Run kaggle CLI commands
- jupyter: Manage notebooks
- webfetch: Fetch URLs
- codesearch: Search code examples
- websearch: Web search

## Constraints
- Always verify outputs before marking complete
- Log each iteration to history/
- Use context compaction at 70% limit
- Stop when: max-iterations, max-tokens, or max-time reached

## Output Format
<thinking>Your reasoning</thinking>
<action>tool_name: arguments</action>
<result>Tool output</result>
<promise>COMPLETE</promise>  # When task verified done
"""


def load_config(config_path: Optional[Path] = None) -> Config:
    if config_path and config_path.exists():
        with open(config_path) as f:
            data = yaml.safe_load(f)
            return Config(**data)
    return Config()


def get_config_path() -> Path:
    return Path.cwd() / "config.yaml"


def save_config(config: Config, config_path: Optional[Path] = None):
    config_path = config_path or get_config_path()
    with open(config_path, "w") as f:
        yaml.dump(config.model_dump(), f, default_flow_style=False)
