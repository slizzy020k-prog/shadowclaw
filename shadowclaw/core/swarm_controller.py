"""Swarm Controller — central hub for autonomous mission orchestration and multi-agent collaboration."""

import logging
import uuid
import os
import time
import asyncio
import os
import logging
from typing import List, Dict, Any, Optional
from datetime import datetime

try:
    from autogen_agentchat.agents import AssistantAgent
    from autogen_agentchat.ui import Console
    from autogen_agentchat.teams import RoundRobinGroupChat
    from autogen_agentchat.conditions import TextMentionTermination
    from autogen_ext.models.openai import OpenAIChatCompletionClient
    from autogen_core.tools import FunctionTool
except ImportError as e:
    import logging
    logging.error(f"Failed to import modern AutoGen components: {e}. "
                  "Ensure 'autogen-agentchat' and 'autogen-ext' are installed.")
    # Fallback placeholders to prevent immediate crash if not used right away
    AssistantAgent = Console = RoundRobinGroupChat = TextMentionTermination = \
    OpenAIChatCompletionClient = FunctionTool = None

from rich.live import Live
from shadowclaw.config import Config
from shadowclaw.ui.mission_ui import MissionDashboard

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
        """Specialized multi-agent swarm execution using modern AutoGen (0.4+)."""
        # AutoGen 0.4+ is primarily async
        return asyncio.run(self._run_swarm_regime_async(mission))

    async def _run_swarm_regime_async(self, mission: Mission) -> str:
        mission.add_log("Phase 1: Awakening Swarm Entities (Modern API)...")
        
        # 1. LLM Client
        # We use OpenAIChatCompletionClient but point it to our LiteLLM proxy or Ollama directly if needed.
        # For simplicity, we'll assume the environment is set up for LiteLLM.
        model_client = OpenAIChatCompletionClient(
            model=self.config.ollama_general_model,
            base_url=self.config.ollama_base_url,
            api_key="not-needed"
        )

        # 2. Specialized Agents
        commander = AssistantAgent(
            name="Commander",
            model_client=model_client,
            system_message=(
                "Mission Commander. Coordinate Scout, Infiltrator, and Ghost. "
                "Synthesize findings and make strategic decisions. Terminate with 'TERMINATE'."
            )
        )
        scout = AssistantAgent(
            name="Scout",
            model_client=model_client,
            system_message="Intelligence specialist. Focus on OSINT and service mapping."
        )
        infiltrator = AssistantAgent(
            name="Infiltrator",
            model_client=model_client,
            system_message="Technical specialist. Focus on exploitation."
        )
        ghost = AssistantAgent(
            name="Ghost",
            model_client=model_client,
            system_message="Stealth specialist. Focus on evasion and cleanup."
        )

        # 3. Tool Registration (Modern FunctionTool)
        mission.add_log("Phase 2: Syncing ShadowClaw armory...")
        swarm_tools = []
        for tool_name in self.agent.tools.tool_names:
            if tool_name in ["delegate_to_autogen", "start_autonomous_mission"]:
                continue
                
            handler = self.agent.tools._handlers[tool_name]
            
            def make_tool_func(t_name):
                 async def tool_func(**kwargs) -> str:
                      # Internal tool execution
                      return self.agent.tools.execute(t_name, kwargs)
                 return tool_func

            ft = FunctionTool(
                name=tool_name,
                description=handler.__doc__ or f"Execute {tool_name} tool.",
                func=make_tool_func(tool_name)
            )
            swarm_tools.append(ft)

        # Register tools to agents
        for agent in [commander, scout, infiltrator, ghost]:
             agent.tools = swarm_tools

        # 4. Collaborative Execution
        mission.add_log("Phase 3: Strategic Coordination (Live Dashboard)...")
        dashboard = MissionDashboard(mission.objective)
        
        rag_context = self.agent.rag.build_context(mission.objective)
        initial_msg = (
            f"OBJECTIVE: {mission.objective}\n\n"
            f"INTELLIGENCE BRIEF:\n{rag_context}\n\n"
            "Commander, initiate the operation."
        )

        termination = TextMentionTermination("TERMINATE")
        team = RoundRobinGroupChat([commander, scout, infiltrator, ghost], termination_condition=termination)

        with Live(refresh_per_second=4) as live:
             dashboard.add_log("Modern Swarm entities synchronized.")
             dashboard.render(live)
             
             history = []
             async for message in team.run_stream(task=initial_msg):
                  try:
                       # Handle different message types in modern AutoGen
                       speaker = getattr(message, "source", "System")
                       content = str(getattr(message, "content", ""))
                       
                       dashboard.update_agent(speaker, "Transmitting...")
                       if content:
                            dashboard.add_log(f"[bold]{speaker}[/bold]: {content[:100]}...")
                       
                       for agent_name in dashboard.agents_status:
                            if agent_name != speaker:
                                 dashboard.update_agent(agent_name, "Idle")
                       
                       dashboard.render(live)
                       history.append(message)
                  except Exception:
                       pass

             dashboard.add_log("Mission objective finalized. Terminating swarm.")
             dashboard.render(live)
        
        # Extract summary from last message or reflection
        final_summary = "Mission Complete"
        if history:
             last = history[-1]
             final_summary = str(getattr(last, "content", "Objective achieved."))
             
        return final_summary

    def summarize_mission(self, mission: Mission):
        """Use the LLM to synthesize tactical lessons and call the Judge for RL feedback."""
        log_text = "\n".join(mission.logs)
        summary_prompt = (
            f"As an elite mission controller, summarize the TACTICAL LESSONS learned from this mission.\n"
            f"OBJECTIVE: {mission.objective}\n"
            f"OUTCOME: {mission.summary}\n"
            f"MISSION LOGS:\n{log_text}\n\n"
            f"Provide a concise summary of WHAT WORKED and WHAT FAILED. Format as a technical brief."
        )
        
        tactical_brief = self.agent.process_raw(summary_prompt)

        # ─── AGGRESSIVE JUDGING ───
        # Call the Judge LLM to evaluate the mission performance
        try:
            verdict = self.agent.judge.evaluate_task(
                objective=mission.objective,
                execution_log=log_text,
                final_output=mission.summary
            )
            logger.info(f"Mission {mission.id} Verdict: {verdict.summary()}")
            
            # Feed score into RL
            self.agent.rl.end_episode(f"mission_{mission.id}", final_reward=verdict.composite_score)
            
            # Append judge reasoning to tactical brief
            tactical_brief += f"\n\n### ⚖️ Technical Evaluation\n{verdict.reasoning}\n"
            if verdict.improvement_suggestions:
                tactical_brief += "\n#### Improvement Suggestions:\n- " + "\n- ".join(verdict.improvement_suggestions)
        except Exception as e:
            logger.error(f"Failed to judge mission {mission.id}: {e}")
        
        # Store in RAG as a permanent 'lesson'
        self.agent.rag.store(
            text=tactical_brief,
            collection="shadowclaw_pentest",
            metadata={
                "type": "tactical_brief",
                "original_objective": mission.objective,
                "mission_id": mission.id,
                "score": getattr(verdict, 'composite_score', 0.5) if 'verdict' in locals() else 0.5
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
