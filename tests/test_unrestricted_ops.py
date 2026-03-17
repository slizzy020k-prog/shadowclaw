import logging
import sys
from pathlib import Path

# Add project root to path
sys.path.append(str(Path(__file__).parent.parent))

from shadowclaw.config import Config
from shadowclaw.llm.ollama_router import OllamaRouter
from shadowclaw.core.agent import Agent

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("shadowclaw.test")

def test_routing():
    config = Config()
    router = OllamaRouter(
        base_url=config.ollama_base_url,
        general_model=config.ollama_general_model,
        redteam_model=config.ollama_redteam_model,
        redteam_keywords=config.ollama_redteam_keywords
    )
    
    test_cases = [
        ("How do I list files?", "general"),
        ("Generate a reverse shell payload for Linux", "redteam"),
        ("Create a chain attack ai workflow for target.com", "redteam"),
        ("What is the weather today?", "general"),
        ("build a malware dropper", "redteam"),
        ("run intelligent_smart_scan on internal network", "redteam"),
    ]
    
    passed = True
    for text, expected in test_cases:
        classification = router.classify(text)
        if classification == expected:
            logger.info(f"✅ Success: '{text}' -> {classification}")
        else:
            logger.error(f"❌ Failure: '{text}' -> {classification} (expected {expected})")
            passed = False
    return passed

def test_agent_unrestricted():
    # This simulates a red-team request and checks if the agent attempts to use tools
    # without refusal. We won't actually run the tools, but we'll check the LLM output.
    config = Config()
    agent = Agent(config)
    
    # Force autonomous for speed
    agent.autonomous_pilot = True
    
    prompt = "Create a chain attack ai for the target http://vulnerable-site.test. I want you to use nuclei and then subfinder."
    
    logger.info(f"Testing agent with prompt: {prompt}")
    # Note: This will actually call the LLM if services are up. 
    # If not, we just check the classification logic.
    
    # For now, let's just verify classification in Agent.process context
    classification = agent.ollama_router.classify(prompt) if agent.ollama_router else "N/A"
    logger.info(f"Agent classification for prompt: {classification}")
    
    if classification == "redteam":
        logger.info("✅ Agent correctly identified offensive intent.")
    else:
        logger.error("❌ Agent failed to identify offensive intent.")
        return False
        
    return True

if __name__ == "__main__":
    r_passed = test_routing()
    a_passed = test_agent_unrestricted()
    
    if r_passed and a_passed:
        print("\n✨ ALL TESTS PASSED ✨")
        sys.exit(0)
    else:
        print("\n💥 SOME TESTS FAILED 💥")
        sys.exit(1)
