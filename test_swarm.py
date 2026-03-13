"""Verification script for ShadowClaw Specialized Swarm Intelligence."""

import logging
from shadowclaw.config import Config
from shadowclaw.core.autogen_worker import AutoGenSwarm

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("test_swarm")

def test_swarm():
    config = Config()
    swarm = AutoGenSwarm(config)
    
    objective = """
    Perform a multi-stage operation for 'example.com':
    1. Reconnaissance: Identify open ports and services.
    2. Exploitation: Identify a vulnerability in one of those services.
    3. Phishing: Draft a psychological pretext to deliver an exploit based on the service.
    
    Coordinate between Recon, Exploit, and Phish specialists. TERMINATE when at least one pretext is drafted.
    """
    
    logger.info("--- Starting Swarm Operation ---")
    result = swarm.run_task(objective)
    logger.info(f"Swarm Result:\n{result}")

if __name__ == "__main__":
    test_swarm()
