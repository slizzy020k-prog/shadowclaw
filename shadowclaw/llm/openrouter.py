import logging
import os
from typing import Any, AsyncGenerator, Dict, Optional

from openai import OpenAI, APIError, APITimeoutError, RateLimitError

logger = logging.getLogger("shadowclaw.llm")


# Provider endpoints
NATIVE_PROVIDERS = {
    "mistralai/": ("https://api.mistral.ai/v1", "MISTRAL_API_KEY"),
    "google/": ("https://generativelanguage.googleapis.com/v1beta/openai", "GEMINI_API_KEY"),
}

# Special model ID mappings for native providers
NATIVE_MODEL_MAPPINGS = {}


class OpenRouterClient:
    """Thin wrapper for OpenRouter chat completions using OpenAI-compatible SDK."""

    def __init__(self, api_key: str, base_url: str = "https://openrouter.ai/api/v1"):
        self.default_api_key = api_key
        self.default_base_url = base_url
        self.clients: Dict[str, OpenAI] = {}  # base_url -> client

    def _get_client(self, base_url: str, api_key: str) -> OpenAI:
        if base_url not in self.clients:
            self.clients[base_url] = OpenAI(
                api_key=api_key,
                base_url=base_url,
                default_headers={
                    "HTTP-Referer": "https://github.com/shadowclaw",
                    "X-Title": "ShadowClaw Agent",
                },
                timeout=120.0,
                max_retries=3,
            )
        return self.clients[base_url]

    def _get_config_for_model(self, model: str) -> tuple[str, str]:
        """Returns (base_url, api_key) for the given model."""
        for prefix, (url, env_var) in NATIVE_PROVIDERS.items():
            if model.startswith(prefix):
                key = os.getenv(env_var)
                if key:
                    logger.debug(f"Direct routing for {model} to {url}")
                    return url, key
        
        return self.default_base_url, self.default_api_key

    def _translate_model_name(self, model: str, base_url: str) -> str:
        """Translates OpenRouter model names to native provider formats."""
        if base_url == self.default_base_url:
            return model  # No translation for OpenRouter
        
        # 1. Strip :free suffix
        translated = model
        if translated.endswith(":free"):
            translated = translated[:-5]
            
        # 2. Extract provider-agnostic name for mapping lookup
        base_name = translated
        if "/" in translated:
            base_name = translated.split("/", 1)[1]

        # 3. Check for special mappings based on the native provider URL
        for provider_prefix, mapping in NATIVE_MODEL_MAPPINGS.items():
            # Find which provider this base_url belongs to
            target_url, _ = NATIVE_PROVIDERS.get(provider_prefix, (None, None))
            if target_url == base_url:
                if base_name in mapping:
                    return mapping[base_name]
                if translated in mapping:
                    return mapping[translated]
            
        # 4. Default: Remove provider prefix (e.g., mistralai/, google/, etc.)
        if "/" in translated:
            # Special case for google/gemini models — they often keep the google/ prefix in some docs but not others.
            translated = translated.split("/", 1)[1]
            
        return translated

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
        base_url, api_key = self._get_config_for_model(model)
        client = self._get_client(base_url, api_key)
        native_model = self._translate_model_name(model, base_url)

        kwargs: dict[str, Any] = {
            "model": native_model,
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
                return self._stream_chat(client, kwargs, stream_callback)
            else:
                response = client.chat.completions.create(**kwargs)
                return self._parse_response(response)
        except (APIError, APITimeoutError, RateLimitError) as e:
            logger.warning(f"API error on model {model} (URL: {base_url}): {e}")
            raise
        except Exception as e:
            logger.error(f"Unexpected error calling {model}: {e}")
            raise

    def _stream_chat(self, client: OpenAI, kwargs: dict[str, Any], stream_callback: Any | None = None) -> dict[str, Any]:
        """Stream chat and accumulate into a single response dict."""
        content_parts: list[str] = []
        tool_calls_acc: dict[int, dict] = {}
        model_used = ""
        finish_reason = ""

        try:
            stream = client.chat.completions.create(**kwargs)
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
