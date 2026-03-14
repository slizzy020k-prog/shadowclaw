"""AutoGen Worker — handles delegation to a multi-agent swarm for complex tasks.

Uses the same OpenRouter free models as the main agent, with Ollama as fallback.
"""

import logging
import os
from typing import Any

from autogen import AssistantAgent, UserProxyAgent, GroupChat, GroupChatManager
from shadowclaw.config import Config

logger = logging.getLogger("shadowclaw.autogen")


class AutoGenSwarm:
    def __init__(self, config: Config):
        self.config = config

        # Build a config_list that mirrors the main agent's model cycling:
        #   1. All free OpenRouter models (primary + fallbacks)
        #   2. Local Ollama models as final fallback
        config_list = []

        # --- OpenRouter models (same free models the agent uses) ---
        api_key = config.openrouter_api_key
        if api_key and not api_key.startswith("sk-or-v1-your"):
            for model_name in config.all_models:
                config_list.append({
                    "model": model_name,
                    "base_url": "https://openrouter.ai/api/v1",
                    "api_key": api_key,
                })

        # --- Ollama local models as fallback ---
        ollama_models = [config.ollama_general_model]
        if config.ollama_redteam_model != config.ollama_general_model:
            ollama_models.append(config.ollama_redteam_model)

        for model_name in ollama_models:
            config_list.append({
                "model": model_name,
                "base_url": f"{config.ollama_base_url}/v1",
                "api_key": "ollama",
            })

        if not config_list:
            logger.warning("No LLM models configured for AutoGen swarm — using Ollama general only.")
            config_list = [{
                "model": config.ollama_general_model,
                "base_url": f"{config.ollama_base_url}/v1",
                "api_key": "ollama",
            }]

        self.llm_config = {
            "config_list": config_list,
            "temperature": 0.4,
        }

        logger.info(f"AutoGen Swarm initialized with {len(config_list)} model(s): "
                     f"{[c['model'] for c in config_list]}")

        # 1. Recon Specialist
        self.recon_agent = AssistantAgent(
            name="ShadowClaw_Recon",
            llm_config=self.llm_config,
            system_message="""You are a reconnaissance specialist. Your goal is to gather as much intelligence as possible.
Use tools like nmap, whois, and directory busters. Focus on surface area and service identification.
Pass your findings to the Exploit specialist for analysis."""
        )

        # 2. Exploit Specialist
        self.exploit_agent = AssistantAgent(
            name="ShadowClaw_Exploit",
            llm_config=self.llm_config,
            system_message="""You are a vulnerability research and exploitation specialist. 
Your goal is to find weaknesses in the services discovered by Recon and craft payloads or proof-of-concepts.
You excel at buffer overflows, injection, and credential dumping.
If social engineering is needed, coordinate with the Phish specialist."""
        )

        # 3. Phish Specialist
        self.phish_agent = AssistantAgent(
            name="ShadowClaw_Phish",
            llm_config=self.llm_config,
            system_message="""You are a social engineering specialist. 
Your goal is to craft highly convincing phishing content, payloads, and psychological pretexts.
Coordinate with the Exploit specialist to deliver payloads via phishing."""
        )

        # 4. The Executor (UserProxy)
        work_dir = os.path.expanduser("~/shadowclaw_workspace")
        os.makedirs(work_dir, exist_ok=True)

        self.user_proxy = UserProxyAgent(
            name="ShadowClaw_Executor",
            human_input_mode="NEVER",
            max_consecutive_auto_reply=15,
            is_termination_msg=lambda x: x.get("content", "") and "TERMINATE" in str(x.get("content", "")).upper(),
            code_execution_config={
                "work_dir": work_dir,
                "use_docker": False,
            },
            system_message="I execute the technical code and commands provided by the specialists and report back the TRUTH of the console output."
        )

    def run_task(self, objective: str) -> str:
        """Run an autonomous task using the internal specialized swarm."""
        logger.info(f"Delegating objective to specialized AutoGen Swarm: {objective}")

        # Setup GroupChat
        groupchat = GroupChat(
            agents=[self.user_proxy, self.recon_agent, self.exploit_agent, self.phish_agent],
            messages=[],
            max_round=20
        )
        manager = GroupChatManager(groupchat=groupchat, llm_config=self.llm_config)

        try:
            chat_result = self.user_proxy.initiate_chat(
                manager,
                message=objective,
                summary_method="reflection_with_llm",
            )
            return f"Swarm Operations Complete. Summary:\n{chat_result.summary}"
        except Exception as e:
            logger.error(f"Swarm Operations Crashed: {e}")
            return f"Swarm task failed: {e}"
