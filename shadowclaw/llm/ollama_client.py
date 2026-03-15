"""Ollama client — wraps local Ollama models via OpenAI-compatible API."""

import logging
import requests
from typing import Any

from openai import OpenAI, APIError, APITimeoutError

logger = logging.getLogger("shadowclaw.llm")


class OllamaClient:
    """Client for local Ollama models. Uses the OpenAI-compatible endpoint."""

    def __init__(self, base_url: str = "http://localhost:11434/v1", model: str = "f0rc3ps/nu11secur1tyAIRedTeam", options: dict[str, Any] | None = None):
        self.base_url = base_url
        self.model = model
        self.options = options or {}
        self.client = OpenAI(
            api_key="ollama",  # Ollama doesn't need a real key
            base_url=base_url,
        )

    @staticmethod
    def is_available(base_url: str = "http://localhost:11434") -> bool:
        """Check if Ollama is running."""
        try:
            r = requests.get(f"{base_url}/api/version", timeout=2)
            return r.status_code == 200
        except Exception:
            return False

    def list_models(self) -> list[str]:
        """List locally available models."""
        try:
            r = requests.get(f"{self.base_url.replace('/v1', '')}/api/tags", timeout=5)
            if r.status_code == 200:
                return [m["name"] for m in r.json().get("models", [])]
        except Exception:
            pass
        return []

    def has_model(self, model: str | None = None) -> bool:
        """Check if a specific model is pulled."""
        target = model or self.model
        models = self.list_models()
        return any(target in m for m in models)

    def chat(
        self,
        messages: list[dict[str, Any]],
        model: str | None = None,
        tools: list[dict] | None = None,
        temperature: float = 0.7,
        max_tokens: int = 16384,
        stream: bool = False,
        stream_callback: Any | None = None,
    ) -> dict[str, Any]:
        """Send chat completion to local Ollama model."""
        use_model = model or self.model

        kwargs: dict[str, Any] = {
            "model": use_model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "stream": stream,
        }
        if self.options:
            kwargs["extra_body"] = {"options": self.options}

        if tools:
            kwargs["tools"] = tools
            kwargs["tool_choice"] = "auto"

        try:
            if stream:
                return self._stream_chat(kwargs, use_model, stream_callback)
            else:
                response = self.client.chat.completions.create(**kwargs)
                return self._parse_response(response)
        except Exception as e:
            logger.error(f"Ollama error on model {use_model}: {e}")
            raise

    def _stream_chat(self, kwargs: dict[str, Any], model_name: str, stream_callback: Any | None = None) -> dict[str, Any]:
        """Stream chat and accumulate response."""
        stream = self.client.chat.completions.create(**kwargs)

        content_parts: list[str] = []
        tool_calls_acc: dict[int, dict] = {}
        finish_reason = ""

        for chunk in stream:
            if not chunk.choices:
                continue
            delta = chunk.choices[0].delta

            if chunk.choices[0].finish_reason:
                finish_reason = chunk.choices[0].finish_reason

            if delta.content:
                content_parts.append(delta.content)
                if stream_callback:
                    stream_callback(delta.content)

            if delta.tool_calls:
                for tc in delta.tool_calls:
                    idx = tc.index
                    if idx not in tool_calls_acc:
                        tool_calls_acc[idx] = {
                            "id": tc.id or "",
                            "type": "function",
                            "function": {"name": "", "arguments": ""},
                        }
                    if tc.id:
                        tool_calls_acc[idx]["id"] = tc.id
                    if tc.function:
                        if tc.function.name:
                            tool_calls_acc[idx]["function"]["name"] = tc.function.name
                        if tc.function.arguments:
                            tool_calls_acc[idx]["function"]["arguments"] += tc.function.arguments

        return {
            "content": "".join(content_parts) if content_parts else None,
            "tool_calls": list(tool_calls_acc.values()) if tool_calls_acc else None,
            "model": model_name,
            "model_used": model_name,
            "finish_reason": finish_reason,
        }

    def _parse_response(self, response) -> dict[str, Any]:
        """Parse a non-streamed response."""
        choice = response.choices[0]
        msg = choice.message

        tool_calls = None
        if msg.tool_calls:
            tool_calls = [
                {
                    "id": tc.id,
                    "type": tc.type,
                    "function": {
                        "name": tc.function.name,
                        "arguments": tc.function.arguments,
                    },
                }
                for tc in msg.tool_calls
            ]

        return {
            "content": msg.content,
            "tool_calls": tool_calls,
            "model": response.model,
            "model_used": response.model,
            "finish_reason": choice.finish_reason,
        }
