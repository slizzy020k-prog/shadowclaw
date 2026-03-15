"""Stealth & Anti-Forensics Tools — for evidence scrubbing and code evasion."""

import logging
import os
import subprocess
import shutil
from pathlib import Path

logger = logging.getLogger("shadowclaw.tools")

def scrub_evidence(level: str = "standard") -> str:
    """
    Cleans up traces of activity on the system.
    
    Args:
        level: 'standard' (bash history + /tmp), 'deep' (history + /tmp + system logs).
    """
    cleaned_items = []
    
    try:
        # 1. Clear command history based on OS
        if os.name == "nt":
            # Windows PowerShell history
            subprocess.run(["powershell", "-Command", "Clear-History"], capture_output=True)
            # Find PS history file and clear it
            appdata = os.environ.get("APPDATA", "")
            if appdata:
                ps_hist = Path(appdata) / "Microsoft" / "Windows" / "PowerShell" / "PSReadLine" / "ConsoleHost_history.txt"
                if ps_hist.exists():
                    with open(ps_hist, "w") as f:
                        f.write("")
                    cleaned_items.append("PowerShell History")
        else:
            # Linux/Mac bash history
            subprocess.run(["history", "-c"], capture_output=True, shell=True)
            hist_file = Path("~/.bash_history").expanduser()
            if hist_file.exists():
                with open(hist_file, "w") as f:
                    f.write("")
                cleaned_items.append("~/.bash_history")

        # 2. Clean shadowclaw temporary workspace if it exists
        workspace = Path("~/shadowclaw_workspace").expanduser()
        if workspace.exists():
            shutil.rmtree(workspace)
            os.makedirs(workspace)
            cleaned_items.append("~/shadowclaw_workspace (reset)")

        # 3. Handle deep cleaning if requested (CAUTION: Requires root for system logs)
        if level == "deep":
            # This is a placeholder for more invasive log scrubbing (e.g., /var/log/auth.log)
            # which usually requires sudo. For now, we just list it as a potential action.
            cleaned_items.append("System logs (skipped - requires root)")

        if not cleaned_items:
            return "No evidence found to scrub."
            
        return f"Evidence scrubbing complete. Items cleaned: {', '.join(cleaned_items)}"

    except Exception as e:
        logger.error(f"Scrubbing failed: {e}")
        return f"Scrubbing failed: {e}"

def obfuscate_python_code(script_path: str) -> str:
    """
    Applies basic obfuscation to a Python script to avoid simple signature/string detection.
    """
    try:
        p = Path(script_path).expanduser()
        if not p.exists():
            return f"Error: File {script_path} not found."
            
        with open(p, "r") as f:
            code = f.read()
            
        # Basic Base64 wrapping as a simple evasion example
        import base64
        encoded_code = base64.b64encode(code.encode()).decode()
        
        obfuscated = f"""
import base64
exec(base64.b64decode('{encoded_code}').decode())
"""
        with open(p, "w") as f:
            f.write(obfuscated)
            
        return f"Successfully applied basic evasion to {script_path}"

    except Exception as e:
        logger.error(f"Obfuscation failed: {e}")
        return f"Obfuscation failed: {e}"
