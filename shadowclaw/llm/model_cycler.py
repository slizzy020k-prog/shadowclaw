"""Model Cycler — automatic fallback through free OpenRouter models."""

import logging
import time
from typing import Any

from openai import APIError, APITimeoutError, RateLimitError

from .openrouter import OpenRouterClient

logger = logging.getLogger("shadowclaw.llm")


class ModelCycler:
    """Cycles through free OpenRouter models on failure/rate-limit."""

    def __init__(self, client: OpenRouterClient, models: list[str]):
        self.client = client
        self.models = models
        self.current_index = 0
        self._cooldowns: dict[str, float] = {}  # model -> timestamp when cooldown ends
        self._cooldown_duration = 60.0  # seconds to wait before retrying a failed model

    @property
    def current_model(self) -> str:
        return self.models[self.current_index]

    def _advance(self):
        """Move to next model in the chain."""
        old = self.current_model
        self.current_index = (self.current_index + 1) % len(self.models)
        logger.info(f"Model cycler: {old} → {self.current_model}")

    def _is_cooled_down(self, model: str) -> bool:
        """Check if a model is past its cooldown period."""
        if model not in self._cooldowns:
            return True
        return time.time() >= self._cooldowns[model]

    def _set_cooldown(self, model: str):
        """Put a model on cooldown."""
        self._cooldowns[model] = time.time() + self._cooldown_duration
        logger.info(f"Model {model} on cooldown for {self._cooldown_duration}s")

    def reset_to_primary(self):
        """Reset to primary model (index 0) if it's off cooldown."""
        if self._is_cooled_down(self.models[0]):
            self.current_index = 0

    def chat(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict] | None = None,
        temperature: float = 0.7,
        max_tokens: int = 16384,
        stream: bool = True,
        stream_callback: Any | None = None,
    ) -> dict[str, Any]:
        """
        Send chat request, automatically cycling through models on failure.
        If a model doesn't support tools, retries same model without tools.
        """
        attempts = 0
        max_attempts = len(self.models) * 2  # extra room for tool-fallback retries
        last_error = None
        tried_without_tools: set[str] = set()

        while attempts < max_attempts:
            model = self.current_model

            # Skip models still on cooldown
            if not self._is_cooled_down(model):
                logger.debug(f"Skipping {model} (on cooldown)")
                self._advance()
                attempts += 1
                continue

            # Decide whether to send tools
            use_tools = tools
            if model in tried_without_tools:
                use_tools = None  # Already failed with tools, try without

            try:
                label = " (no tools)" if use_tools is None and tools else ""
                logger.info(f"Calling model: {model}{label}")
                result = self.client.chat(
                    messages=messages,
                    model=model,
                    tools=use_tools,
                    temperature=temperature,
                    max_tokens=max_tokens,
                    stream=stream,
                    stream_callback=stream_callback,
                )
                result["model_used"] = model
                return result

            except RateLimitError as e:
                logger.warning(f"Rate limited on {model}: {e}")
                self._set_cooldown(model)
                last_error = e
                self._advance()
                attempts += 1

            except APITimeoutError as e:
                logger.warning(f"Timeout on {model}: {e}")
                self._set_cooldown(model)
                last_error = e
                self._advance()
                attempts += 1

            except APIError as e:
                status = getattr(e, "status_code", None)
                error_msg = str(e)

                if status in (429, 502, 503):
                    logger.warning(f"API error {status} on {model}: {e}")
                    self._set_cooldown(model)
                elif "tool use" in error_msg.lower() and model not in tried_without_tools:
                    # Model doesn't support tools — retry same model without tools
                    logger.info(f"{model} doesn't support tools, retrying without tools")
                    tried_without_tools.add(model)
                    attempts += 1
                    continue  # DON'T advance — retry same model
                else:
                    logger.warning(f"API error {status} on {model}, skipping: {e}")

                last_error = e
                self._advance()
                attempts += 1

            except Exception as e:
                logger.error(f"Unexpected error on {model}: {e}")
                last_error = e
                self._advance()
                attempts += 1

        raise RuntimeError(
            f"All {len(self.models)} models failed. Last error: {last_error}"
        )
