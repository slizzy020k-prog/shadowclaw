import logging
import time
from typing import Any
from .litellm_router import LiteLLMRouter

logger = logging.getLogger("shadowclaw.llm")


class ModelCycler:
    """Cycles through models using LiteLLMRouter on failure/rate-limit."""

    def __init__(self, router: LiteLLMRouter, models: list[str]):
        self.router = router
        self.models = models
        self.current_index = 0
        self._cooldowns: dict[str, float] = {}  # model -> timestamp when cooldown ends
        self._cooldown_duration = 60.0  # seconds to wait before retrying a failed model

    @property
    def current_model(self) -> str:
        """Get the currently active model name with index bounds safety."""
        if not self.models:
            raise ValueError("Model list is empty")
        # Ensure index is within bounds (handles runtime list changes)
        safe_index = self.current_index % len(self.models)
        return self.models[safe_index]

    def _advance(self):
        """Move to next model in the chain with bounds safety."""
        old = self.current_model
        # Ensure we stay in bounds even if models list changed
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
        stream: bool = False, # LiteLLM router handles stream accumulation if needed
        stream_callback: Any | None = None,
    ) -> dict[str, Any]:
        """
        Send chat request via LiteLLM router, automatically cycling on failure.
        """
        attempts = 0
        max_attempts = len(self.models)
        last_error = None

        while attempts < max_attempts:
            model = self.current_model

            if not self._is_cooled_down(model):
                self._advance()
                attempts += 1
                continue

            try:
                logger.info(f"Calling unified router: {model}")
                result = self.router.chat(
                    messages=messages,
                    model=model,
                    tools=tools,
                    temperature=temperature,
                    max_tokens=max_tokens,
                    stream=stream,
                )
                return result

            except Exception as e:
                logger.warning(f"Router error on {model}: {e}")
                self._set_cooldown(model)
                last_error = e
                self._advance()
                attempts += 1

        raise RuntimeError(
            f"All {len(self.models)} models failed via LiteLLM. Last error: {last_error}"
        )
