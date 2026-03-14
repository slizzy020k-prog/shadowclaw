"""Mission Orchestrator — autonomous planning and execution engine."""

import logging
import uuid
import time
from typing import List, Dict, Any, Optional
from datetime import datetime

logger = logging.getLogger("shadowclaw.core.orchestrator")

class MissionStatus:
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"

class Mission:
    def __init__(self, objective: str, mission_id: Optional[str] = None):
        uid = str(mission_id) if mission_id else uuid.uuid4().hex
        self.id = uid[:8]
        self.objective = objective
        self.status = MissionStatus.PENDING
        self.steps: List[Dict[str, Any]] = []
        self.created_at = datetime.now()
        self.started_at: Optional[datetime] = None
        self.completed_at: Optional[datetime] = None
        self.logs: List[str] = []

    def add_log(self, message: str):
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.logs.append(f"[{timestamp}] {message}")

class MissionOrchestrator:
    """Orchestrates complex missions by breaking them down and using an Agent."""

    def __init__(self, agent):
        self.agent = agent
        self.active_missions: Dict[str, Mission] = {}

    def create_mission(self, objective: str) -> Mission:
        mission = Mission(objective)
        self.active_missions[mission.id] = mission
        logger.info(f"Created Mission {mission.id}: {objective}")
        return mission

    def run_mission(self, mission_id: str):
        """Execute a mission autonomously."""
        mission = self.active_missions.get(mission_id)
        if not mission:
            return "Error: Mission not found."

        if mission.status == MissionStatus.RUNNING:
            return "Error: Mission already running."

        mission.status = MissionStatus.RUNNING
        mission.started_at = datetime.now()
        mission.add_log("Commencing autonomous mission.")

        # Automation Loop
        try:
            # 1. Plan Phase
            mission.add_log("Phase 1: Strategizing...")
            plan_prompt = f"Plan a step-by-step strategy to achieve this objective: {mission.objective}. Return a bulleted list of high-level steps."
            plan = self.agent.process(plan_prompt, autonomous=True)
            mission.add_log(f"Strategy formulated: {plan[:100]}...")
            
            # 2. Execution Phases
            # In a real system, we'd parse the plan and execute steps.
            # For this MVP, we let the Agent loop handle it proactively.
            mission.add_log("Phase 2: Execution in progress...")
            final_result = self.agent.process(
                f"Execute the mission: {mission.objective}. Use all necessary tools autonomously until complete.",
                autonomous=True
            )
            
            mission.status = MissionStatus.COMPLETED
            mission.completed_at = datetime.now()
            mission.add_log("Mission completed successfully.")
            return final_result

        except Exception as e:
            mission.status = MissionStatus.FAILED
            mission.add_log(f"Mission failed: {e}")
            logger.error(f"Mission {mission_id} failed: {e}")
            return f"Mission Failure: {e}"

    def get_mission_summary(self, mission_id: str) -> Dict[str, Any]:
        mission = self.active_missions.get(mission_id)
        if not mission:
            return {"error": "Not found"}
        
        return {
            "id": mission.id,
            "objective": mission.objective,
            "status": mission.status,
            "created_at": mission.created_at.isoformat(),
            "logs": mission.logs
        }
