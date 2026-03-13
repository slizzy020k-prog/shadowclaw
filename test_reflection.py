"""Verification script for ShadowClaw Reflection & Tactical Learning."""

import logging
from shadowclaw.config import Config
from shadowclaw.core.agent import Agent

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("test_reflection")

def test_reflection():
    config = Config()
    agent = Agent(config)
    
    # 1. Simulate a successful interaction with a specific "lesson"
    logger.info("--- Step 1: Simulating a mock session with a tactical lesson ---")
    mock_session_id = "mock-recon-01"
    agent.sqlite.create_session(mock_session_id)
    agent.sqlite.save_message(mock_session_id, "user", "Scrape https://example.com/login")
    agent.sqlite.save_message(mock_session_id, "assistant", "I tried scraping Example.com but the standard engine failed. I switched to Scrapling with stealth=True and successfully retrieved the login form.")
    
    # 2. Trigger Reflection
    logger.info("--- Step 2: Triggering Reflection Agent ---")
    agent.reflect(limit_sessions=10) # Reflect on all recent including mock
    
    # 3. Verify lesson storage
    lessons = agent.reflection.get_tactical_context("scraping example.com")
    logger.info(f"Retrieved Tactical Context:\n{lessons}")
    
    if "Scrapling" in lessons or "stealth" in lessons:
        logger.info("✅ SUCCESS: Tactical lesson distilled and retrieved!")
    else:
        logger.info("❌ FAILURE: No tactical lesson found for query.")

    # 4. Verify injection in main loop
    logger.info("--- Step 4: Verifying injection into prompt ---")
    messages = agent._build_messages("How should I scrape example.com?")
    system_content = messages[0]["content"]
    
    if "TACTICAL LESSONS" in system_content:
        logger.info("✅ SUCCESS: Tactical lessons injected into system prompt!")
    else:
        logger.info("❌ FAILURE: Tactical lessons section missing from prompt.")

if __name__ == "__main__":
    test_reflection()
