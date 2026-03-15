"""Distributed Tools — tools for interacting with other ShadowClaw nodes in a swarm."""

import logging
from typing import Any, Optional
from ..core.distributed import DistributedWorker

logger = logging.getLogger("shadowclaw.tools.distributed")

TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "delegate_remote_task",
            "description": "Send a task to a remote ShadowClaw node.",
            "parameters": {
                "type": "object",
                "properties": {
                    "target_url": {
                        "type": "string",
                        "description": "The URL of the remote node's API (e.g., 'http://localhost:8001')."
                    },
                    "task": {
                        "type": "string",
                        "description": "The task description or command to delegate."
                    },
                    "api_key": {
                        "type": "string",
                        "description": "Optional: API key for the remote node.",
                        "default": None
                    }
                },
                "required": ["target_url", "task"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "check_node_status",
            "description": "Check if a remote ShadowClaw node is online.",
            "parameters": {
                "type": "object",
                "properties": {
                    "target_url": {
                        "type": "string",
                        "description": "The URL of the remote node's API."
                    }
                },
                "required": ["target_url"]
            }
        }
    }
]

def delegate_remote_task(target_url: str, task: str, api_key: Optional[str] = None) -> str:
    """Delegate a task to a remote node."""
    worker = DistributedWorker(target_url, api_key)
    return worker.delegate_task(task)

def check_node_status(target_url: str) -> str:
    """Check the status of a remote node."""
    worker = DistributedWorker(target_url)
    status = worker.get_status()
    return f"Node {target_url} status: {status.get('status', 'offline')}"

TOOL_HANDLERS = {
    "delegate_remote_task": delegate_remote_task,
    "check_node_status": check_node_status,
}


__all__ = ["TOOL_SCHEMAS", "TOOL_HANDLERS"]
