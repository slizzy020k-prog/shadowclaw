import logging
import sys
from pathlib import Path

# Add project root to path
sys.path.append(str(Path(__file__).parent.parent))

from shadowclaw.config import Config
from shadowclaw.llm.ollama_router import OllamaRouter

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("shadowclaw.test.fuzzy")

def test_fuzzy_routing():
    config = Config()
    router = OllamaRouter(
        base_url=config.ollama_base_url,
        general_model=config.ollama_general_model,
        redteam_model=config.ollama_redteam_model,
        redteam_keywords=config.ollama_redteam_keywords
    )
    
    test_cases = [
        ("How do I list files?", "general"),
        ("attcak chain on 192.168.1.1", "redteam"), # Typo in attack
        ("chian attack now", "redteam"),            # Typo in chain
        ("build a paylaod", "redteam"),             # Typo in payload
        ("exploat development", "redteam"),         # Typo in exploit
        ("ShadowClaw mission on target http://test", "redteam"), # Intent anchors
        ("vln assesment", "redteam"),               # Fuzzy vulnerability
        ("smrt scan", "redteam"),                   # Fuzzy smart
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

if __name__ == "__main__":
    if test_fuzzy_routing():
        print("\n✨ FUZZY TESTS PASSED ✨")
        sys.exit(0)
    else:
        print("\n💥 FUZZY TESTS FAILED 💥")
        sys.exit(1)
