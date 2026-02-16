"""Minimax model adapter for Kaggle Code Agent."""

import os
from typing import Any, AsyncIterator, Optional

import httpx


class MinimaxModel:
    def __init__(
        self,
        api_key: Optional[str] = None,
        model: str = "minimax-2.5",
        base_url: str = "https://api.minimax.chat/v1",
        max_tokens: int = 32000,
        temperature: float = 0.7,
    ):
        self.api_key = api_key or os.getenv("MINIMAX_API_KEY") or os.getenv("OPENAI_API_KEY")
        self.model = model
        self.base_url = base_url
        self.max_tokens = max_tokens
        self.temperature = temperature

    def _get_headers(self) -> dict:
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

    def chat(
        self,
        messages: list[dict[str, str]],
        system_prompt: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        stream: bool = False,
    ) -> dict[str, Any]:
        if not self.api_key:
            raise ValueError("API key not configured. Set MINIMAX_API_KEY or OPENAI_API_KEY")

        all_messages = []
        if system_prompt:
            all_messages.append({"role": "system", "content": system_prompt})
        all_messages.extend(messages)

        payload = {
            "model": self.model,
            "messages": all_messages,
            "temperature": temperature or self.temperature,
            "max_tokens": max_tokens or self.max_tokens,
            "stream": stream,
        }

        with httpx.Client(timeout=120.0) as client:
            response = client.post(
                f"{self.base_url}/chat/completions",
                headers=self._get_headers(),
                json=payload,
            )
            response.raise_for_status()
            return response.json()

    def chat_stream(
        self,
        messages: list[dict[str, str]],
        system_prompt: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> AsyncIterator[str]:
        if not self.api_key:
            raise ValueError("API key not configured")

        all_messages = []
        if system_prompt:
            all_messages.append({"role": "system", "content": system_prompt})
        all_messages.extend(messages)

        payload = {
            "model": self.model,
            "messages": all_messages,
            "temperature": temperature or self.temperature,
            "max_tokens": max_tokens or self.max_tokens,
            "stream": True,
        }

        with httpx.Client(timeout=120.0) as client:
            with client.stream(
                "POST",
                f"{self.base_url}/chat/completions",
                headers=self._get_headers(),
                json=payload,
            ) as response:
                response.raise_for_status()
                for line in response.iter_lines():
                    if line.startswith("data: "):
                        data = line[6:]
                        if data == "[DONE]":
                            break
                        try:
                            chunk = json.loads(data)
                            content = (
                                chunk.get("choices", [{}])[0].get("delta", {}).get("content", "")
                            )
                            if content:
                                yield content
                        except json.JSONDecodeError:
                            continue

    def count_tokens(self, text: str) -> int:
        return len(text) // 4

    def estimate_cost(self, input_tokens: int, output_tokens: int) -> float:
        input_rate = 0.01
        output_rate = 0.03
        return (input_tokens * input_rate + output_tokens * output_rate) / 1000


import json


class MockModel:
    """Mock model for testing without API access."""

    def __init__(self, *args, **kwargs):
        pass

    def chat(self, messages: list[dict], **kwargs) -> dict:
        last_message = messages[-1]["content"] if messages else ""

        responses = []

        if "thinking" in last_message.lower() or "<thinking>" in last_message.lower():
            responses.append(
                {
                    "choices": [
                        {
                            "message": {
                                "role": "assistant",
                                "content": "<thinking>I'll analyze the task and execute the appropriate tools to complete it.</thinking>\n<action>bash: ls -la</action>\n<result>Total files in directory: 15</result>",
                            }
                        }
                    ],
                    "usage": {"prompt_tokens": 100, "completion_tokens": 50},
                }
            )
        elif "<promise>" in last_message:
            responses.append(
                {
                    "choices": [
                        {"message": {"role": "assistant", "content": "<promise>COMPLETE</promise>"}}
                    ],
                    "usage": {"prompt_tokens": 50, "completion_tokens": 10},
                }
            )
        else:
            responses.append(
                {
                    "choices": [
                        {
                            "message": {
                                "role": "assistant",
                                "content": "<thinking>Executing the task step by step.</thinking>\n<action>python: print('Hello from Kaggle Code Agent!')</action>\n<result>Hello from Kaggle Code Agent!</result>",
                            }
                        }
                    ],
                    "usage": {"prompt_tokens": 100, "completion_tokens": 50},
                }
            )

        return responses[0]

    def count_tokens(self, text: str) -> int:
        return len(text) // 4

    def estimate_cost(self, input_tokens: int, output_tokens: int) -> float:
        return 0.0


def get_model(use_mock: bool = False, **kwargs) -> Any:
    if use_mock:
        return MockModel(**kwargs)
    try:
        return MinimaxModel(**kwargs)
    except Exception:
        return MockModel(**kwargs)
