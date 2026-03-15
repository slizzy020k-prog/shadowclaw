"""Token Counter — estimates token usage and trims messages to fit context windows."""

import logging
from typing import Any

logger = logging.getLogger("shadowclaw.llm")

# Approximate tokens-per-character ratios for different content types.
# Using a conservative 1 token ≈ 3.5 characters (GPT-family average).
CHARS_PER_TOKEN = 3.5

# Default context limits for common free models
MODEL_CONTEXT_LIMITS = {
    "default": 16384,
    "qwen/qwen3-coder:free": 32768,
    "nvidia/nemotron-nano-9b-v2:free": 8192,
    "deepseek/deepseek-chat-v3-0324:free": 32768,
    "nu11secur1ty": 8192,  # Typical local model limit
    "qwen3.5-uncensored": 32768,
}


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
            func = tc.get("function", {})
            total += estimate_tokens(func.get("name", ""))
            
            # Extract arguments handle both dict and string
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
    preserve_last_n: int = 4,
) -> list[dict[str, Any]]:
    """
    Trim message history to fit within a token budget.
    
    Strategy:
    - Always keep the system prompt (first message)
    - Always keep the last N messages (recent context)
    - Drop oldest user/assistant turns from the middle
    
    Args:
        messages: Full message list
        max_tokens: Maximum token budget
        preserve_system: Keep the system message
        preserve_last_n: Number of recent messages to always keep
    
    Returns:
        Trimmed message list that fits within budget
    """
    current_tokens = count_message_tokens(messages)
    
    if current_tokens <= max_tokens:
        return messages  # No trimming needed
    
    logger.warning(
        f"Token budget exceeded: {current_tokens}/{max_tokens}. "
        f"Trimming {len(messages)} messages..."
    )
    
    # Split into: [system] + [droppable middle] + [preserved tail]
    system_msgs = []
    if preserve_system and messages and messages[0].get("role") == "system":
        system_msgs = [messages[0]]
        remaining = messages[1:]
    else:
        remaining = list(messages)
    
    # Preserve the last N messages
    if len(remaining) <= preserve_last_n:
        # Can't trim further, just return what we have
        return system_msgs + remaining
    
    tail = remaining[-preserve_last_n:]
    middle = remaining[:-preserve_last_n]
    
    # Drop messages from the middle (oldest first) until we fit
    while middle and count_message_tokens(system_msgs + middle + tail) > max_tokens:
        dropped = middle.pop(0)
        logger.debug(f"Dropped {dropped.get('role', '?')} message ({estimate_tokens(dropped.get('content', ''))} tokens)")
    
    result = system_msgs + middle + tail
    final_tokens = count_message_tokens(result)
    logger.info(f"Trimmed to {len(result)} messages ({final_tokens} tokens)")
    return result
