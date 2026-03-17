"""Semgrep Security Scanning Tool — auto-discovers vulnerabilities in code."""

import logging
import subprocess
from typing import Any

logger = logging.getLogger("shadowclaw.tools")

TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "semgrep_scan",
            "description": "Runs a Semgrep security scan on a directory to find vulnerabilities.",
            "parameters": {
                "type": "object",
                "properties": {
                    "target_dir": {
                        "type": "string",
                        "description": "Directory to scan (default: current directory)",
                        "default": "."
                    },
                    "config": {
                        "type": "string",
                        "description": "Semgrep config to use (default: auto)",
                        "default": "auto"
                    }
                }
            }
        }
    }
]

def semgrep_scan(target_dir: str = ".", config: str = "auto", **kwargs) -> str:
    """Runs a Semgrep scan."""
    try:
        cmd = ["semgrep", "--config", config, "--text", target_dir]
        logger.info(f"Running Semgrep scan: {' '.join(cmd)}")
        
        # Use a timeout of 5 minutes for large repos
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=300
        )
        
        output = result.stdout
        if result.returncode != 0:
            if not output:
                output = result.stderr
            return f"⚠️ Semgrep scan completed with findings or errors:\n{output}"
            
        return f"✅ Semgrep scan completed. No critical issues found or output was:\n{output}"
        
    except subprocess.TimeoutExpired:
        return "❌ Semgrep scan timed out (limit: 5m)."
    except Exception as e:
        logger.error(f"Semgrep scan failed: {e}")
        return f"❌ Semgrep scan failed: {str(e)}"

TOOL_HANDLERS = {
    "semgrep_scan": semgrep_scan
}
