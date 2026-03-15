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
        stream_callback: Any | None = None,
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
                return self._stream_chat(kwargs, stream_callback)
            else:
                response = self.client.chat.completions.create(**kwargs)
                return self._parse_response(response)
        except (APIError, APITimeoutError, RateLimitError) as e:
            logger.warning(f"OpenRouter API error on model {model}: {e}")
            raise
        except Exception as e:
            logger.error(f"Unexpected error calling {model}: {e}")
            raise

    def _stream_chat(self, kwargs: dict[str, Any], stream_callback: Any | None = None) -> dict[str, Any]:
        """Stream chat and accumulate into a single response dict."""
        content_parts: list[str] = []
        tool_calls_acc: dict[int, dict] = {}
        model_used = ""
        finish_reason = ""

        try:
            stream = self.client.chat.completions.create(**kwargs)
            for chunk in stream:
                if not getattr(chunk, 'choices', None):
                    continue
                delta = chunk.choices[0].delta
                model_used = getattr(chunk, 'model', model_used)

                if getattr(chunk.choices[0], 'finish_reason', None):
                    finish_reason = chunk.choices[0].finish_reason

                # Content
                if getattr(delta, 'content', None):
                    content_parts.append(delta.content)
                    if stream_callback:
                        stream_callback(delta.content)

                # Tool calls (streamed incrementally)
                if getattr(delta, 'tool_calls', None):
                    for tc in delta.tool_calls:
                        idx = getattr(tc, 'index', 0)
                        if idx not in tool_calls_acc:
                            tool_calls_acc[idx] = {
                                "id": getattr(tc, 'id', ""),
                                "type": "function",
                                "function": {"name": "", "arguments": ""},
                            }
                        if getattr(tc, 'id', None):
                            tool_calls_acc[idx]["id"] = tc.id
                        if getattr(tc, 'function', None):
                            if getattr(tc.function, 'name', None):
                                tool_calls_acc[idx]["function"]["name"] = tc.function.name
                            if getattr(tc.function, 'arguments', None):
                                tool_calls_acc[idx]["function"]["arguments"] += tc.function.arguments
        except Exception as e:
            logger.error(f"Stream generation error on {kwargs.get('model', 'unknown')}: {e}")
            raise # Raise to allow ModelCycler to catch and fallback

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
