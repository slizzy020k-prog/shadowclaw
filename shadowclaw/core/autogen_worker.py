"""AutoGen Worker Compatibility Layer — routes legacy AutoGenSwarm calls to SwarmController."""

import logging
from typing import Any, Optional
from shadowclaw.core.swarm_controller import SwarmController, MissionRegime

# Import these for test patching compatibility with modern API
from autogen_agentchat.agents import AssistantAgent
from autogen_agentchat.teams import RoundRobinGroupChat as GroupChat
# Legacy UserProxyAgent doesn't exist in the same way, but we can mock it 
# for tests that just want a placeholder.
UserProxyAgent = Any 
GroupChatManager = Any

logger = logging.getLogger("shadowclaw.core.swarm")

class AutoGenSwarm:
    """Legacy wrapper for SwarmController to maintain test compatibility."""
    
    def __init__(self, config: Any, agent: Optional[Any] = None):
        self.config = config
        self.agent = agent
        if agent:
             self.controller = agent.swarm
        else:
             # Fallback for tests that don't provide an agent
             self.controller = SwarmController(agent=None, config=config)
        
        # Expose llm_config for tests (best effort mapping)
        self.llm_config = {"model": config.ollama_general_model}

    def run_task(self, objective: str) -> str:
        """Legacy method to run a swarm task."""
        mission = self.controller.create_mission(objective, regime=MissionRegime.SWARM)
        return self.controller.run_mission(mission.id)
