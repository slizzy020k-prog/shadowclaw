"""Distributed Worker — enables ShadowClaw nodes to communicate and delegate tasks across the network."""

import logging
import requests
from typing import Any, Optional

logger = logging.getLogger("shadowclaw.core")

class DistributedWorker:
    """Manages communication with remote ShadowClaw nodes."""

    def __init__(self, api_url: str, api_key: Optional[str] = None):
        self.api_url = api_url.rstrip("/")
        self.api_key = api_key

    def delegate_task(self, task: str) -> str:
        """Send a task to a remote worker node."""
        logger.info(f"Delegating task to remote node at {self.api_url}: {task[:50]}...")
        
        headers = {}
        if self.api_key:
            headers["X-API-Key"] = self.api_key

        try:
            response = requests.post(
                f"{self.api_url}/delegate",
                json={"task": task},
                headers=headers,
                timeout=30
            )
            response.raise_for_status()
            return response.json().get("result", "No result returned.")
        except Exception as e:
            logger.error(f"Failed to delegate task to {self.api_url}: {e}")
            return f"Error: Remote delegation failed: {e}"

    def get_status(self) -> dict:
        """Check the status of the remote node."""
        try:
            response = requests.get(f"{self.api_url}/status", timeout=5)
            response.raise_for_status()
            return response.json()
        except Exception:
            return {"status": "offline"}
