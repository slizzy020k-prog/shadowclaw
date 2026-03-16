"""Swarm Controller — central hub for autonomous mission orchestration and multi-agent collaboration."""

import logging
import uuid
import os
import time
from typing import List, Dict, Any, Optional
from datetime import datetime

from autogen import AssistantAgent, UserProxyAgent, GroupChat, GroupChatManager
from shadowclaw.config import Config

logger = logging.getLogger("shadowclaw.core.swarm")

class MissionRegime:
    SOLO = "solo"    # Single agent execution
    SWARM = "swarm"  # Multi-agent specialized collaboration

class MissionStatus:
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"

class Mission:
    def __init__(self, objective: str, regime: str = MissionRegime.SOLO, mission_id: Optional[str] = None):
        uid = str(mission_id) if mission_id else uuid.uuid4().hex
        self.id = uid[:8]
        self.objective = objective
        self.regime = regime
        self.status = MissionStatus.PENDING
        self.created_at = datetime.now()
        self.started_at: Optional[datetime] = None
        self.completed_at: Optional[datetime] = None
        self.logs: List[str] = []
        self.summary: Optional[str] = None

    def add_log(self, message: str):
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.logs.append(f"[{timestamp}] {message}")

class SwarmController:
    """Orchestrates mission execution using either solo agents or specialized swarms."""

    def __init__(self, agent, config: Config):
        self.agent = agent
        self.config = config
        self.active_missions: Dict[str, Mission] = {}
        
        # Initialize LLM config for Swarm (AutoGen)
        self.swarm_llm_config = self._build_swarm_llm_config()

    def _build_swarm_llm_config(self) -> Dict[str, Any]:
        """Mirrors the model cycling logic for the swarm agents."""
        config_list = []
        api_key = self.config.openrouter_api_key
        
        # OpenRouter Models
        if api_key and not api_key.startswith("sk-or-v1-your"):
            for model_name in self.config.all_models:
                config_list.append({
                    "model": model_name,
                    "base_url": "https://openrouter.ai/api/v1",
                    "api_key": api_key,
                })

        # Ollama Fallbacks
        ollama_models = [self.config.ollama_general_model]
        if self.config.ollama_redteam_model != self.config.ollama_general_model:
            ollama_models.append(self.config.ollama_redteam_model)

        for model_name in ollama_models:
            config_list.append({
                "model": model_name,
                "base_url": f"{self.config.ollama_base_url}/v1",
                "api_key": "ollama",
            })

        return {
            "config_list": config_list,
            "temperature": 0.4,
        }

    def create_mission(self, objective: str, regime: str = MissionRegime.SOLO) -> Mission:
        mission = Mission(objective, regime)
        self.active_missions[mission.id] = mission
        logger.info(f"Created {regime.upper()} Mission {mission.id}: {objective}")
        return mission

    def run_mission(self, mission_id: str) -> str:
        """Execute a mission autonomously based on its regime."""
        mission = self.active_missions.get(mission_id)
        if not mission or mission.status == MissionStatus.RUNNING:
            return "Error: Mission invalid or already running."

        mission.status = MissionStatus.RUNNING
        mission.started_at = datetime.now()
        mission.add_log(f"Commencing {mission.regime} mission.")

        try:
            if mission.regime == MissionRegime.SWARM:
                result = self._run_swarm_regime(mission)
            else:
                result = self._run_solo_regime(mission)

            mission.completed_at = datetime.now()
            mission.summary = result
            mission.add_log("Mission completed successfully. Synthesizing memory...")
            
            # Synthesize long-term memory from this mission
            self.summarize_mission(mission)
            
            return result

        except Exception as e:
            if mission:
                mission.status = MissionStatus.FAILED
                mission.add_log(f"CRITICAL FAILURE: {e}")
            logger.exception(f"Mission {mission_id} failed")
            return f"Mission Failed: {e}"

    def _run_solo_regime(self, mission: Mission) -> str:
        """Single agent autonomous execution."""
        mission.add_log("Phase 1: Solo Strategizing...")
        plan = self.agent.process(
            f"Strategize and execute this mission objective: {mission.objective}. "
            "Use tools autonomously and report final outcome.",
            autonomous=True
        )
        return plan

    def _run_swarm_regime(self, mission: Mission) -> str:
        """Specialized multi-agent swarm execution using AutoGen."""
        mission.add_log("Phase 1: Awakening Swarm Entities...")
        
        # 1. Specialized Agents
        scout = AssistantAgent(
            name="Scout",
            llm_config=self.swarm_llm_config,
            system_message="Intelligence specialist. Focus on OSINT, recon, and service mapping."
        )
        infiltrator = AssistantAgent(
            name="Infiltrator",
            llm_config=self.swarm_llm_config,
            system_message="Technical specialist. Focus on exploitation, credential access, and technical bypasses."
        )
        ghost = AssistantAgent(
            name="Ghost",
            llm_config=self.swarm_llm_config,
            system_message="Stealth specialist. Focus on EDR evasion, log cleaning, and artifact minimization."
        )
        
        # 2. User Proxy (The Hand)
        work_dir = os.path.expanduser("~/shadowclaw_workspace/swarm")
        os.makedirs(work_dir, exist_ok=True)
        
        hand = UserProxyAgent(
            name="The_Hand",
            human_input_mode="NEVER",
            max_consecutive_auto_reply=10,
            is_termination_msg=lambda x: "TERMINATE" in str(x.get("content", "")).upper(),
            code_execution_config={"work_dir": work_dir, "use_docker": False}
        )

        # 3. Collaborative Execution
        mission.add_log("Phase 2: Swarm Coordination in progress...")
        groupchat = GroupChat(agents=[hand, scout, infiltrator, ghost], messages=[], max_round=20)
        manager = GroupChatManager(groupchat=groupchat, llm_config=self.swarm_llm_config)
        
        chat_result = hand.initiate_chat(manager, message=mission.objective, summary_method="reflection_with_llm")
        return chat_result.summary

    def summarize_mission(self, mission: Mission):
        """Use the LLM to synthesize a 'Tactical Lesson' from the mission logs and summary."""
        log_text = "\n".join(mission.logs)
        summary_prompt = (
            f"As an elite mission controller, summarize the TACTICAL LESSONS learned from this mission.\n"
            f"OBJECTIVE: {mission.objective}\n"
            f"OUTCOME: {mission.summary}\n"
            f"MISSION LOGS:\n{log_text}\n\n"
            f"Provide a concise summary of WHAT WORKED and WHAT FAILED. Format as a technical brief."
        )
        
        tactical_brief = self.agent.process_raw(summary_prompt)
        
        # Store in RAG as a permanent 'lesson'
        self.agent.rag.store(
            text=tactical_brief,
            collection="shadowclaw_pentest",
            metadata={
                "type": "tactical_brief",
                "original_objective": mission.objective,
                "mission_id": mission.id
            }
        )
        logger.info(f"Synthesized and stored tactical brief for mission {mission.id}")

    def get_status(self, mission_id: str) -> Dict[str, Any]:
        m = self.active_missions.get(mission_id)
        if not m: return {"error": "Mission not found"}
        return {
            "id": m.id, "objective": m.objective, "regime": m.regime,
            "status": m.status, "summary": m.summary, "logs": m.logs
        }
