from shadowclaw.config import Config
from shadowclaw.core.agent import Agent

config = Config()
agent = Agent(config)

print(f"Ollama enabled config: {config.ollama_enabled}")
print(f"Unified Router (LiteLLM) instantiated: {agent.router is not None}")

if agent.router:
    print("LiteLLM Router is active.")
    print(f"General model configured: {config.ollama_general_model}")
