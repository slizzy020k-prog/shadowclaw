"""Training Loop — processes RL trajectories into datasets for local fine-tuning."""

import json
import logging
from pathlib import Path
from typing import List, Dict

logger = logging.getLogger("shadowclaw.rl")

class RLDatasetBuilder:
    """Processes recorded trajectories into fine-tuning datasets."""

    def __init__(self, trajectories_dir: str = "~/.shadowclaw/rl_trajectories"):
        self.trajectories_dir = Path(trajectories_dir).expanduser()
        self.output_dir = self.trajectories_dir.parent / "datasets"
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def build_dataset_from_successful_turns(self, min_reward: float = 0.5) -> str:
        """
        Parses all .jsonl files and extracts (system + state) -> action pairs
        where the reward was high.
        """
        dataset = []
        
        if not self.trajectories_dir.exists():
            return "Error: Trajectories directory not found."

        for file in self.trajectories_dir.glob("*.jsonl"):
            try:
                with open(file, "r") as f:
                    for line in f:
                        step = json.loads(line)
                        if step.get("reward", 0) >= min_reward:
                            # Format for SFT (Supervised Fine-Tuning)
                            # This follows the ChatML or Alpaca format depending on the model
                            entry = {
                                "instruction": "You are a cybersecurity agent. Given the following state, choose the correct action.",
                                "input": step["state"],
                                "output": json.dumps(step["action"]),
                                "session_id": step["session_id"]
                            }
                            dataset.append(entry)
            except Exception as e:
                logger.error(f"Failed to process {file}: {e}")

        if not dataset:
            return "No high-reward steps found in trajectories."

        output_file = self.output_dir / "sft_dataset.json"
        with open(output_file, "w") as f:
            json.dump(dataset, f, indent=4)

        return f"Dataset created: {output_file} ({len(dataset)} examples)"

    def trigger_local_finetune(self):
        """
        Placeholder for triggering Unsloth or PEFT on the generated dataset.
        Requires high-end GPU resources and specific libraries.
        """
        # In a real-world local lab, this would call a subprocess to run:
        # python scripts/finetune_ollama.py --dataset datasets/sft_dataset.json
        return "Fine-tuning trigger ready. Requires local GPU and 'unsloth/peft' environment."

if __name__ == "__main__":
    builder = RLDatasetBuilder()
    print(builder.build_dataset_from_successful_turns())
