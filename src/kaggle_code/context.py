"""Context compaction and management for Kaggle Code Agent."""

import json
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Optional


@dataclass
class ContextWindow:
    system_prompt: str = ""
    messages: list[dict[str, str]] = field(default_factory=list)
    artifacts: list[dict] = field(default_factory=list)
    token_limit: int = 128000

    def total_tokens(self) -> int:
        content = self.system_prompt
        for msg in self.messages:
            content += msg.get("content", "")
        return len(content) // 4

    def usage_percent(self) -> float:
        return (self.total_tokens() / self.token_limit) * 100

    def needs_compaction(self, threshold: float = 70.0) -> bool:
        return self.usage_percent() >= threshold


class ContextCompactor:
    def __init__(self, threshold: float = 70.0):
        self.threshold = threshold

    def compact(self, context: ContextWindow) -> ContextWindow:
        if not context.needs_compaction(self.threshold):
            return context

        compacted = ContextWindow(
            system_prompt=context.system_prompt,
            token_limit=context.token_limit,
        )

        compacted.artifacts = context.artifacts[-10:]

        recent_messages = context.messages[-10:]

        summary = self._create_summary(context.messages[:-10])

        compacted.messages = [
            {"role": "system", "content": f"Previous context summary:\n{summary}"}
        ] + recent_messages

        return compacted

    def _create_summary(self, old_messages: list[dict]) -> str:
        if not old_messages:
            return "No previous context."

        summary_parts = []
        for i, msg in enumerate(old_messages):
            role = msg.get("role", "unknown")
            content = msg.get("content", "")
            if len(content) > 500:
                content = content[:500] + "..."
            summary_parts.append(f"{role}: {content}")

        return "\n\n".join(summary_parts[-20:])

    def extract_key_info(self, context: ContextWindow) -> dict:
        key_info = {
            "iteration": None,
            "scores": [],
            "errors": [],
            "artifacts": [],
            "last_actions": [],
        }

        for msg in context.messages:
            content = msg.get("content", "")
            if "<promise>" in content and "COMPLETE" in content:
                key_info["iteration"] = "COMPLETE"
            if "Score:" in content or "LB:" in content:
                key_info["scores"].append(content[:100])
            if "Error:" in content or "error" in content.lower():
                key_info["errors"].append(content[:200])

        return key_info


class ContextManager:
    def __init__(self, token_limit: int = 128000, compaction_threshold: float = 70.0):
        self.token_limit = token_limit
        self.compactor = ContextCompactor(threshold=compaction_threshold)
        self.context = ContextWindow(token_limit=token_limit)
        self._history: list[ContextWindow] = []

    def set_system_prompt(self, prompt: str):
        self.context.system_prompt = prompt

    def add_message(self, role: str, content: str):
        self.context.messages.append(
            {
                "role": role,
                "content": content,
                "timestamp": datetime.now().isoformat(),
            }
        )

    def add_artifact(self, name: str, content: str, artifact_type: str = "file"):
        self.context.artifacts.append(
            {
                "name": name,
                "content": content,
                "type": artifact_type,
                "timestamp": datetime.now().isoformat(),
            }
        )

    def compact_if_needed(self) -> bool:
        if self.context.needs_compaction(self.compactor.threshold):
            old_context = self.context
            self._history.append(old_context)
            self.context = self.compactor.compact(old_context)
            return True
        return False

    def get_messages(self) -> list[dict[str, str]]:
        return self.context.messages

    def get_context_for_model(self) -> str:
        parts = [self.context.system_prompt]
        for msg in self.context.messages:
            parts.append(f"\n{msg['role']}: {msg['content']}")
        return "\n".join(parts)

    def get_token_count(self) -> int:
        return self.context.total_tokens()

    def get_usage_percent(self) -> float:
        return self.context.usage_percent()

    def clear(self):
        self._history.append(self.context)
        self.context = ContextWindow(token_limit=self.token_limit)

    def snapshot(self) -> dict:
        return {
            "token_count": self.get_token_count(),
            "usage_percent": self.get_usage_percent(),
            "message_count": len(self.context.messages),
            "artifact_count": len(self.context.artifacts),
            "history_count": len(self._history),
        }


def build_initial_context(
    system_prompt: str,
    prompt: str,
    state_context: dict,
    history_summary: list[dict],
) -> ContextManager:
    ctx = ContextManager()
    ctx.set_system_prompt(system_prompt)

    context_str = f"""## Current Task
{prompt}

## Project State
{json.dumps(state_context, indent=2)}

## Recent History
{json.dumps(history_summary, indent=2)}
"""
    ctx.add_message("system", context_str)

    return ctx
