"""Proxy Manager — handles rotation and health checks for offensive proxies and VPNs."""

import logging
import requests
import random
from typing import List, Optional

logger = logging.getLogger("shadowclaw.core.stealth")

class ProxyManager:
    """Manages a pool of stealth proxies."""

    def __init__(self, proxy_list: List[str] = None):
        self.proxies = proxy_list or []
        self.current_proxy: Optional[str] = None

    def rotate_proxy(self) -> Optional[str]:
        """Select a new proxy from the pool."""
        if not self.proxies:
            logger.warning("No proxies available in pool.")
            return None
        
        self.current_proxy = random.choice(self.proxies)
        logger.info(f"Stealth: Rotated to new proxy: {self.current_proxy}")
        return self.current_proxy

    def check_health(self, proxy: str) -> bool:
        """Verify if a proxy is still alive and stealthy."""
        try:
            resp = requests.get("https://api.ipify.org?format=json", proxies={"http": proxy, "https": proxy}, timeout=5)
            return resp.status_code == 200
        except Exception:
            return False

    def get_stealth_session(self) -> requests.Session:
        """Return a requests session pre-configured with the current proxy."""
        session = requests.Session()
        if self.current_proxy:
            session.proxies = {"http": self.current_proxy, "https": self.current_proxy}
        return session

class GhostMode:
    """Coordinates various stealth protocols to ensure the agent remains undetected."""

    def __init__(self, agent: Any):
        self.agent = agent
        self.proxy_mgr = ProxyManager()
        self.active = False

    def activate(self):
        """Enable all stealth protocols."""
        logger.info("GHOST MODE INITIATED.")
        self.active = True
        
        # 1. Mask Environment
        from shadowclaw.tools.evasion import mask_environment
        mask_environment()
        
        # 2. Start Proxy Rotation (if proxies configured)
        self.proxy_mgr.rotate_proxy()
        
        self.agent.add_log("Ghost Mode: Environment masked and proxy rotation active.")

    def deactivate(self):
        self.active = False
        logger.info("Ghost Mode deactivated.")
