from shadowclaw.config import Config
from shadowclaw.core.agent import Agent

config = Config()
agent = Agent(config)

print(f"Ollama enabled config: {config.ollama_enabled}")
print(f"Router instantiated: {agent.ollama_router is not None}")
print(f"use_ollama bool: {agent.use_ollama}")
if agent.ollama_router:
    print(f"General has_model: {agent.ollama_router.general_client.has_model()}")
    print(f"Redteam has_model: {agent.ollama_router.redteam_client.has_model()}")
