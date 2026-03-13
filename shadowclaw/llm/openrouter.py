"""OpenRouter API client — wraps the OpenAI SDK pointed at OpenRouter."""

import logging
from typing import Any, AsyncGenerator

from openai import OpenAI, APIError, APITimeoutError, RateLimitError

logger = logging.getLogger("shadowclaw.llm")


class OpenRouterClient:
    """Thin wrapper for OpenRouter chat completions using OpenAI-compatible SDK."""

    def __init__(self, api_key: str, base_url: str = "https://openrouter.ai/api/v1"):
        self.client = OpenAI(
            api_key=api_key,
            base_url=base_url,
            default_headers={
                "HTTP-Referer": "https://github.com/shadowclaw",
                "X-Title": "ShadowClaw Agent",
            },
        )

    def chat(
        self,
        messages: list[dict[str, Any]],
        model: str,
        tools: list[dict] | None = None,
        temperature: float = 0.7,
        max_tokens: int = 16384,
        stream: bool = False,
    ) -> dict[str, Any]:
        """Send a chat completion request. Returns the full response dict."""
        kwargs: dict[str, Any] = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "stream": stream,
        }
        if tools:
            kwargs["tools"] = tools
            kwargs["tool_choice"] = "auto"

        try:
            if stream:
                return self._stream_chat(kwargs)
            else:
                response = self.client.chat.completions.create(**kwargs)
                return self._parse_response(response)
        except (APIError, APITimeoutError, RateLimitError) as e:
            logger.warning(f"OpenRouter API error on model {model}: {e}")
            raise
        except Exception as e:
            logger.error(f"Unexpected error calling {model}: {e}")
            raise

    def _stream_chat(self, kwargs: dict[str, Any]) -> dict[str, Any]:
        """Stream chat and accumulate into a single response dict."""
        stream = self.client.chat.completions.create(**kwargs)

        content_parts: list[str] = []
        tool_calls_acc: dict[int, dict] = {}
        model_used = ""
        finish_reason = ""

        for chunk in stream:
            if not chunk.choices:
                continue
            delta = chunk.choices[0].delta
            model_used = chunk.model or model_used

            if chunk.choices[0].finish_reason:
                finish_reason = chunk.choices[0].finish_reason

            # Content
            if delta.content:
                content_parts.append(delta.content)

            # Tool calls (streamed incrementally)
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

        result: dict[str, Any] = {
            "content": "".join(content_parts) if content_parts else None,
            "tool_calls": list(tool_calls_acc.values()) if tool_calls_acc else None,
            "model": model_used,
            "finish_reason": finish_reason,
        }
        return result

    def _parse_response(self, response) -> dict[str, Any]:
        """Parse a non-streamed response into a clean dict."""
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
            "finish_reason": choice.finish_reason,
        }
