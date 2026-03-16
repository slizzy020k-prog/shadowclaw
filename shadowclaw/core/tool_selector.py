"""Tool Selector — uses RL telemetry to prioritize the most successful tools for a given objective."""

import logging
import json
from pathlib import Path
from typing import List, Dict, Any

logger = logging.getLogger("shadowclaw.core.selector")

class ToolSelector:
    """Heuristic-based tool selection based on success history."""

    def __init__(self, data_dir: Path):
        self.trajectories_path = data_dir / "rl_trajectories"
        self.success_history: Dict[str, Dict[str, float]] = {} # tool_name -> {success_count, total_count}

    def _load_history(self):
        """Load and aggregate success rates from RL trajectory files."""
        if not self.trajectories_path.exists():
            return

        for path in self.trajectories_path.glob("*.jsonl"):
            try:
                with open(path, "r") as f:
                    for line in f:
                        data = json.loads(line)
                        tool_name = data.get("action", {}).get("tool")
                        reward = data.get("reward", 0.0)
                        
                        if tool_name:
                            stats = self.success_history.get(tool_name, {"success": 0, "total": 0})
                            stats["total"] += 1
                            if reward > 0.5:
                                stats["success"] += 1
                            self.success_history[tool_name] = stats
            except Exception as e:
                logger.warning(f"Failed to parse trajectory {path}: {e}")

    def prioritize_tools(self, available_tools: List[str]) -> List[str]:
        """Sort available tools by their historical success rate."""
        self._load_history()
        
        def score(tool):
            stats = self.success_history.get(tool)
            if not stats or stats["total"] == 0:
                return 0.5 # Unknown tools get neutral score
            return stats["success"] / stats["total"]

        sorted_tools = sorted(available_tools, key=score, reverse=True)
        return sorted_tools
