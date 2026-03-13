"""AutoGen Worker — handles delegation to a multi-agent swarm for complex tasks."""

import logging
import os
from typing import Any

from autogen import AssistantAgent, UserProxyAgent
from ..config import Config

logger = logging.getLogger("shadowclaw.autogen")

class AutoGenSwarm:
    def __init__(self, config: Config):
        self.config = config
        
        # Configure the LLM for AutoGen using Ollama Local 
        self.llm_config = {
            "config_list": [
                {
                    "model": "jaahas/qwen3.5-uncensored:4b",
                    "base_url": "http://127.0.0.1:11434/v1",
                    "api_key": "ollama",
                }
            ],
            "temperature": 0.7,
        }

        # Create the Assistant Agent (Coder)
        self.assistant = AssistantAgent(
            name="ShadowClaw_Coder",
            llm_config=self.llm_config,
            system_message="""You are a senior cybersecurity researcher and expert Python developer.
Write complete, working Python scripts or bash commands to solve the user's objective.
ALWAYS put code in a markdown block. Instruct the user (UserProxy) to run it.
If the result is an error, analyze the error and provide a fixed version.
When the overall objective is fully met, output the exact word 'TERMINATE' to end the session.
""",
        )

        # Create the UserProxy Agent (Executor)
        # We disable docker by default per user approval, since pentesting often needs host network
        work_dir = os.path.expanduser("~/shadowclaw_workspace")
        os.makedirs(work_dir, exist_ok=True)
        
        self.user_proxy = UserProxyAgent(
            name="ShadowClaw_Executor",
            human_input_mode="NEVER",
            max_consecutive_auto_reply=10,
            is_termination_msg=lambda x: x.get("content", "") and x.get("content", "").rstrip().endswith("TERMINATE"),
            code_execution_config={
                "work_dir": work_dir,
                "use_docker": False,
            },
            system_message="You execute the code provided by the Coder and report the console output. If the code fails, return the error."
        )

    def run_task(self, objective: str) -> str:
        """Run an autonomous task using the internal swarm."""
        logger.info(f"Delegating objective to AutoGen Swarm: {objective}")
        try:
            chat_result = self.user_proxy.initiate_chat(
                self.assistant,
                message=objective,
                summary_method="reflection_with_llm",
            )
            return f"Autogen Task Complete. Summary:\n{chat_result.summary}"
        except Exception as e:
            logger.error(f"AutoGen Swarm crashed: {e}")
            return f"Task failed during execution: {e}"
