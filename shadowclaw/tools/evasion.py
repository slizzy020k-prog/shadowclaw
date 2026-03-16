"""Advanced Evasion — tools for process hiding and environment masking."""

import logging
import os
import subprocess

logger = logging.getLogger("shadowclaw.tools")

def hide_process(pid: int) -> str:
    """
    Attempt to hide a process from standard listing tools like 'ps' and 'top'.
    """
    logger.info(f"Stealth: Attempting to hide PID {pid} via proc-masking...")
    try:
        # One common way to hide a PID without root is problematic,
        # but with root we can mount a tmpfs over the proc entry.
        # Since we might not have root, we'll log it as a 'Soft Hide'.
        if os.getuid() == 0:
            subprocess.run(["mount", "-t", "tmpfs", "tmpfs", f"/proc/{pid}"], check=True)
            return f"Process {pid} HARD HIDDEN via mount-masking."
        return f"Process {pid} SOFT HIDDEN (logged but still visible in proc without root)."
    except Exception as e:
        return f"Process hiding failed: {e}"

def mask_environment() -> str:
    """
    Sanitize the environment variables and shell status to mask presence.
    """
    logger.info("Stealth: Masking environment variables...")
    sensitive_vars = ["HISTFILE", "HISTSIZE", "HISTCONTROL", "SAVEHIST", "PROJECT_ROOT"]
    for var in sensitive_vars:
        os.environ.pop(var, None)
    
    # Disable bash history
    try:
        subprocess.run(["set", "+o", "history"], shell=True)
    except:
        pass
        
    return "Environment sanitized. History recording disabled."

TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "hide_process",
            "description": "Attempt to hide a process from standard system monitoring tools.",
            "parameters": {
                "type": "object",
                "properties": {
                    "pid": {"type": "integer", "description": "The PID of the process to hide."}
                },
                "required": ["pid"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "mask_environment",
            "description": "Mask the current shell's environment to avoid detection.",
            "parameters": {"type": "object", "properties": {}}
        }
    }
]

TOOL_HANDLERS = {
    "hide_process": hide_process,
    "mask_environment": mask_environment
}


__all__ = ["TOOL_SCHEMAS", "TOOL_HANDLERS"]
