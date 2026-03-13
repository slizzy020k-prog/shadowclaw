"""Tool calling handler — converts agent tools to OpenAI function schemas and parses results."""

import json
import logging
from typing import Any, Callable

logger = logging.getLogger("shadowclaw.llm")


def build_tool_schema(
    name: str,
    description: str,
    parameters: dict[str, Any],
    required: list[str] | None = None,
) -> dict:
    """Build an OpenAI-format tool schema from components."""
    schema: dict[str, Any] = {
        "type": "function",
        "function": {
            "name": name,
            "description": description,
            "parameters": {
                "type": "object",
                "properties": parameters,
            },
        },
    }
    if required:
        schema["function"]["parameters"]["required"] = required
    return schema


def parse_tool_calls(response: dict[str, Any]) -> list[dict[str, Any]]:
    """
    Parse tool calls from an LLM response into a clean list.
    Returns list of: {id, name, arguments (parsed dict)}
    """
    raw_calls = response.get("tool_calls")
    if not raw_calls:
        return []

    parsed = []
    for tc in raw_calls:
        func = tc.get("function", {})
        args_str = func.get("arguments", "{}")

        try:
            arguments = json.loads(args_str)
        except json.JSONDecodeError:
            logger.warning(f"Failed to parse tool call args: {args_str}")
            arguments = {"raw": args_str}

        parsed.append({
            "id": tc.get("id", ""),
            "name": func.get("name", ""),
            "arguments": arguments,
        })

    return parsed


def build_tool_result_message(tool_call_id: str, content: str) -> dict[str, Any]:
    """Build a tool result message to send back to the LLM."""
    return {
        "role": "tool",
        "tool_call_id": tool_call_id,
        "content": content,
    }


def build_assistant_tool_call_message(tool_calls: list[dict]) -> dict[str, Any]:
    """Build an assistant message containing tool calls (for conversation history)."""
    return {
        "role": "assistant",
        "content": None,
        "tool_calls": [
            {
                "id": tc["id"],
                "type": "function",
                "function": {
                    "name": tc["name"],
                    "arguments": json.dumps(tc["arguments"]) if isinstance(tc["arguments"], dict) else tc["arguments"],
                },
            }
            for tc in tool_calls
        ],
    }
