"""Agent Lightning Trainer — collects RL trajectory data to fine-tune the agent."""

import logging
import json
import os
from pathlib import Path

logger = logging.getLogger("shadowclaw.rl")

class RLTracker:
    """Tracks interaction trajectories for Agent Lightning reinforcement learning.
    
    Since computing resources/online learning servers might not be setup locally,
    this currently serves as a telemetry recorder for offline PPO training later.
    """
    
    def __init__(self, data_dir: Path):
        self.data_dir = data_dir / "rl_trajectories"
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.current_trajectory = []
        
        try:
            # We import it here to ensure it's available, though we primarily
            # implement the client-side telemetry harvesting logic ourselves.
            import agentlightning
            self.enabled = True
            logger.info("Agent Lightning RL tracker initialized.")
        except ImportError:
            self.enabled = False
            logger.warning("agentlightning not installed. Trajectories won't be synced.")
            
    def log_step(self, session_id: str, state: str, action: dict, reward: float):
        """Record a single step (state, action, reward)."""
        if not self.enabled:
            return
            
        step = {
            "session_id": session_id,
            "state": state, # The user prompt + history summary
            "action": action, # The tool call / command run
            "reward": reward, # 1.0 for success, 0.0 for failure, etc.
        }
        self.current_trajectory.append(step)
        
    def end_episode(self, session_id: str, final_reward: float):
        """End the episode and flush to disk."""
        if not self.enabled or not self.current_trajectory:
            return
            
        # Apply final reward to the last step as a terminal state
        self.current_trajectory[-1]["terminal_reward"] = final_reward
        
        outfile = self.data_dir / f"trajectory_{session_id}.jsonl"
        try:
            with open(outfile, 'a') as f:
                for step in self.current_trajectory:
                    f.write(json.dumps(step) + "\n")
            logger.info(f"Saved RL trajectory for {session_id} [{len(self.current_trajectory)} steps].")
        except Exception as e:
            logger.error(f"Failed to save trajectory: {e}")
            
        # Clear out for the next
        self.current_trajectory = []
