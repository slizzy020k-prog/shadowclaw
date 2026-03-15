"""System Management Tools — allows the agent to self-heal and manage its environment."""

import subprocess
from pathlib import Path
import logging

logger = logging.getLogger("shadowclaw.tools")

TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "sync_arsenal_tools",
            "description": (
                "Synchronize and install missing offensive security tools (nmap, zaproxy, nuclei, etc.) "
                "from the system repositories. Use this if you encounter 'command not found' errors "
                "during an operation."
            ),
            "parameters": {
                "type": "object",
                "properties": {},
            },
        },
    }
]

def sync_arsenal_tools(**kwargs) -> str:
    """Run the arsenal.sh script to install missing dependencies."""
    # Find the script relative to this file
    # shadowclaw/tools/system_management.py -> Project/arsenal.sh
    project_root = Path(__file__).parent.parent.parent
    script_path = project_root / "arsenal.sh"
    
    if not script_path.exists():
        return f"Error: Arsenal sync script not found at {script_path}"
    
    try:
        process = subprocess.run(
            ["bash", str(script_path), "--yes"],
            capture_output=True,
            text=True,
            check=True
        )
        return (
            "✅ Arsenal synchronization initiated successfully.\n"
            f"── Output ──\n{process.stdout}\n"
            "The system is now updating its offensive stack in the background."
        )
    except subprocess.CalledProcessError as e:
        return f"❌ Failed to sync arsenal: {e.stderr or str(e)}"
    except Exception as e:
        return f"❌ Unexpected error during arsenal sync: {e}"

TOOL_HANDLERS = {
    "sync_arsenal_tools": sync_arsenal_tools,
}

__all__ = ["TOOL_SCHEMAS", "TOOL_HANDLERS"]
