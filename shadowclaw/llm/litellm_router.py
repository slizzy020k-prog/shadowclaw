"""LiteLLM Router — unifies all LLM providers (Ollama, OpenRouter, Mistral, etc.)."""

import logging
import os
from typing import Any, Optional

try:
    import litellm
    import weave
    from litellm import completion, RateLimitError, ServiceUnavailableError
except ImportError:
    # Fallback to direct client logic if litellm is not installed
    litellm = None
    weave = None

logger = logging.getLogger("shadowclaw.llm")

# Configure LiteLLM
if litellm:
    litellm.telemetry = False
    litellm.drop_params = True # Ignore params not supported by provider

class LiteLLMRouter:
    """Router that uses LiteLLM to handle completions across multiple providers."""

    def __init__(self, config: dict[str, Any]):
        self.config = config
        self.ollama_base = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
        self.openrouter_key = os.getenv("OPENROUTER_API_KEY")
        
        if weave:
            try:
                weave.init("shadowclaw-supercharge")
                logger.info("W&B Weave tracing initialized.")
            except Exception as e:
                logger.warning(f"Weave init failed: {e}")

    def chat(
        self,
        messages: list[dict[str, Any]],
        model: str,
        tools: list[dict] | None = None,
        temperature: float = 0.7,
        max_tokens: int = 16384,
        stream: bool = False,
        **kwargs
    ) -> dict[str, Any]:
        """Send completion request via LiteLLM."""
        if not litellm:
            raise ImportError("litellm not installed. Run: pip install litellm")

        # Map ShadowClaw model IDs to LiteLLM format if needed
        full_model = model
        if model.startswith("ollama/"):
            pass # Keep as is, litellm handles ollama/model
        elif "/" not in model and not model.startswith("gpt-"):
            # Default to ollama if no provider prefix and not a known cloud model
            full_model = f"ollama/{model}"
        
        # OpenRouter handle
        if "openrouter/" not in full_model and self.openrouter_key and not full_model.startswith("ollama/"):
             # Optional: auto-prefix with openrouter/ if desired
             pass

        try:
            response = completion(
                model=full_model,
                messages=messages,
                tools=tools,
                temperature=temperature,
                max_tokens=max_tokens,
                stream=stream,
                api_base=self.ollama_base if "ollama" in full_model else None,
                **kwargs
            )
            
            if stream:
                return self._handle_stream(response, full_model)
            else:
                return self._parse_response(response, full_model)

        except Exception as e:
            logger.error(f"LiteLLM error on {full_model}: {e}")
            raise

    def _parse_response(self, response: Any, model_name: str) -> dict[str, Any]:
        """Convert LiteLLM response to ShadowClaw format."""
        choice = response.choices[0]
        msg = choice.message
        
        return {
            "content": msg.content,
            "tool_calls": self._extract_tool_calls(msg),
            "model": model_name,
            "model_used": getattr(response, "model", model_name),
            "finish_reason": choice.finish_reason,
            "usage": getattr(response, "usage", {}),
        }

    def _handle_stream(self, stream_gen: Any, model_name: str) -> dict[str, Any]:
        """Handle streamed response (simplified for internal use)."""
        # Note: ShadowClaw currently prefers non-streaming for tool-heavy loops
        # but we implement basic accumulation here.
        content = ""
        tool_calls = []
        
        for chunk in stream_gen:
            delta = chunk.choices[0].delta
            if delta.content:
                content += delta.content
            # Tool call accumulation is complex in LiteLLM/OpenAI, 
            # we use their internal tool_call merging if possible.
            # Simplified for now.
        
        return {
            "content": content,
            "tool_calls": None, # Complex tool streaming left for specialized clients
            "model": model_name,
        }

    def _extract_tool_calls(self, message: Any) -> list[dict] | None:
        """Extract tool calls from LiteLLM message object."""
        if not hasattr(message, "tool_calls") or not message.tool_calls:
            return None
            
        return [
            {
                "id": tc.id,
                "type": "function",
                "function": {
                    "name": tc.function.name,
                    "arguments": tc.function.arguments,
                },
            }
            for tc in message.tool_calls
        ]
