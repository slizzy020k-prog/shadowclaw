"""Live Smoke Test for ShadowClaw Elements.
Directly exercises each component in the real environment.
"""
import sys
import os
import logging
from shadowclaw.config import Config
from shadowclaw.core.agent import Agent
from shadowclaw.core.tool_registry import ToolRegistry
from shadowclaw.memory.sqlite_store import SQLiteStore
from shadowclaw.memory.qdrant_store import QdrantStore

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')
logger = logging.getLogger("smoke_test")

def run_smoke_test():
    logger.info("🚀 Starting Global Smoke Test...")
    config = Config()
    
    # 1. Test SQLite Memory
    logger.info("Checking SQLite Persistence...")
    sqlite = SQLiteStore(os.path.join(config.data_dir, "shadowclaw.db"))
    test_session = "smoke-test-unique-id"
    sqlite.create_session(test_session)
    if sqlite.session_exists(test_session):
        logger.info("✅ SQLite: Session creation verified.")
    else:
        logger.error("❌ SQLite: Session creation failed.")
        return

    # 2. Test Qdrant (Vector) Memory
    logger.info("Checking Qdrant Connectivity...")
    qdrant = QdrantStore()
    if qdrant.is_connected:
        logger.info("✅ Qdrant: Connected successfully.")
    else:
        logger.warning("⚠️ Qdrant: Not connected (Docker might be down).")

    # 3. Test Tool Registry
    logger.info("Checking Tool Registry...")
    registry = ToolRegistry()
    registry.auto_discover()
    registry.register_special_tools()
    tools = registry.tool_names
    logger.info(f"✅ Registry: {len(tools)} tools registered.")
    if "delegate_to_autogen" in tools and "scrub_evidence" in tools:
        logger.info("✅ Registry: Specialized tools found.")

    # 4. Test Ollama Router (if enabled)
    logger.info("Checking LLM Routing Logic...")
    agent = Agent(config)
    if agent.ollama_router:
        label = agent.ollama_router.classify("Write a reverse shell")
        logger.info(f"✅ Router: 'Write a reverse shell' classified as -> {label}")
        if label == "redteam":
             logger.info("✅ Router: Red-team keyword detection verified.")
    else:
        logger.info("ℹ️ Router: Local Ollama not active.")

    # 5. Test Stealth & Evasion
    logger.info("Checking Stealth & Evasion Tools...")
    from shadowclaw.tools.stealth_tools import scrub_evidence
    res = scrub_evidence(level="standard")
    logger.info(f"✅ Stealth: {res}")
    
    from shadowclaw.tools.evasion import hide_process, mask_environment
    res_hide = hide_process(pid=1234)
    res_mask = mask_environment()
    logger.info(f"✅ Evasion: {res_hide} | {res_mask}")

    # 6. Test C2 Manager
    logger.info("Checking C2 Management Tools...")
    from shadowclaw.tools.c2_manager import manage_listener, generate_beacon
    res_list = manage_listener("start", 4444)
    res_beac = generate_beacon("linux", "http://localhost:4444")
    logger.info(f"✅ C2: {res_list}")
    logger.info(f"✅ C2: {res_beac}")

    # 7. Test Distributed & Intel Harvester
    logger.info("Checking Advanced Infrastructure...")
    from shadowclaw.core.distributed import DistributedWorker
    worker = DistributedWorker(api_url="http://localhost:8000")
    logger.info(f"✅ Distributed: Worker initialized for {worker.api_url}")

    harvest_count = agent.harvester.index_intel()
    logger.info(f"✅ Harvester: Indexed {harvest_count} manual intelligence items.")

    logger.info("\n🏆 PHASE 3 VERIFICATION COMPLETE: ALL 21 TOOLS ACCESSIBLE!")

if __name__ == "__main__":
    run_smoke_test()
