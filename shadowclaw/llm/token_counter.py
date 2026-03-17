"""Token Counter — estimates token usage and trims messages to fit context windows."""

import logging
from typing import Any

logger = logging.getLogger("shadowclaw.llm")

# Conservative ratio: 1 token ≈ 2.0 characters (safer for hex/binary code)
# GPT models average 3.5-4, but offensive payloads are denser.
CHARS_PER_TOKEN = 2.0

# Default context limits for common models
MODEL_CONTEXT_LIMITS = {
    "default": 16384,
    "qwen/qwen3-coder:free": 32768,
    "nvidia/nemotron-3-super-120b": 128000,
    "meta-llama/llama-3.3-70b": 128000,
    "google/gemini": 32768,        # Conservative for free-tier gems
    "arcee-ai/trinity": 16384,
    "step-3.5": 32768,
    "nu11secur1ty": 32768,         # Increased from 8192
    "qwen3.5-uncensored": 32768,
}

# The number of tokens to reserve for the LLM's response
GENERATION_RESERVE = 3072


try:
    import tiktoken
    ENCODER = tiktoken.get_encoding("cl100k_base")
except ImportError:
    ENCODER = None

def estimate_tokens(text: str) -> int:
    """Fast token estimation."""
    if not text:
        return 0
    if ENCODER:
        try:
            return len(ENCODER.encode(text))
        except Exception as e:
            logger.debug(f"tiktoken encoding failed: {e}")
            pass
    return max(1, int(len(text) / CHARS_PER_TOKEN))


def count_message_tokens(messages: list[dict[str, Any]]) -> int:
    """Estimate total tokens across all messages."""
    total = 0
    for msg in messages:
        # Each message has ~4 tokens of overhead (role, formatting)
        total += 4
        content = msg.get("content", "")
        if content:
            total += estimate_tokens(content)
        # Tool calls add extra tokens
        tool_calls = msg.get("tool_calls", [])
        for tc in tool_calls:
            # Handle both list of dicts and raw strings if needed
            if isinstance(tc, dict):
                func = tc.get("function", {})
                total += estimate_tokens(func.get("name", ""))
                args = func.get("arguments", "")
                if isinstance(args, str):
                    total += estimate_tokens(args)
                elif isinstance(args, dict):
                    import json
                    total += estimate_tokens(json.dumps(args))
    return total


def get_context_limit(model: str) -> int:
    """Get the context window size for a model."""
    # Check exact match first
    if model in MODEL_CONTEXT_LIMITS:
        return MODEL_CONTEXT_LIMITS[model]
    # Check partial match
    for key, limit in MODEL_CONTEXT_LIMITS.items():
        if key in model:
            return limit
    return MODEL_CONTEXT_LIMITS["default"]


def trim_messages(
    messages: list[dict[str, Any]],
    max_tokens: int,
    preserve_system: bool = True,
    preserve_last_n: int = 6,
) -> list[dict[str, Any]]:
    """
    Trim message history to fit within a token budget.
    """
    # ── Safety Check: Leave room for response ──
    budget = max_tokens - GENERATION_RESERVE
    if budget < 2048:
        budget = 2048 # Absolute minimum to avoid starvation
        
    current_tokens = count_message_tokens(messages)
    
    if current_tokens <= budget:
        return messages
    
    logger.warning(
        f"Token budget exceeded: {current_tokens}/{budget} (Limit: {max_tokens}). "
        f"Performing AGGRESSIVE session trimming..."
    )
    
    system_msgs = []
    if preserve_system and messages and messages[0].get("role") == "system":
        system_msgs = [messages[0]]
        remaining = messages[1:]
    else:
        remaining = list(messages)
    
    if len(remaining) <= preserve_last_n:
        return system_msgs + remaining
    
    # V2.2: Dynamic preservation. If we have a massive history, 
    # we reduce 'tail' size to ensure the budget is met.
    tail_size = min(preserve_last_n, len(remaining) // 2)
    tail = remaining[-tail_size:]
    middle = remaining[:-tail_size]
    
    # Aggressively pop from the front of 'middle' (oldest non-system context)
    while middle and count_message_tokens(system_msgs + middle + tail) > budget:
        middle.pop(0)
    
    # Final check: If still over budget, shrink the tail
    while tail and count_message_tokens(system_msgs + tail) > budget:
        tail.pop(0)

    result = system_msgs + middle + tail
    logger.info(f"Aggressively trimmed to {len(result)} messages ({count_message_tokens(result)} tokens)")
    return result
