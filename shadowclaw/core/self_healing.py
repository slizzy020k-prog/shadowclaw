"""Self-Healing Engine — Autonomous recovery and proactive maintenance."""

import os
import sys
import logging
import subprocess
from pathlib import Path
from datetime import datetime

logger = logging.getLogger("shadowclaw.core")

class SelfHealer:
    """Manages autonomous system repair and maintenance across platforms."""

    def __init__(self, agent=None):
        self.agent = agent
        self.os_type = sys.platform  # 'linux' or 'win32'
        self.is_arch = self._check_if_arch()
        self.project_root = Path(__file__).parent.parent.parent
        self.log_file = self.project_root / "shadowclaw_healing.log"

    def log_event(self, message: str, level: str = "INFO"):
        """Log a healing event to a persistent file."""
        timestamp = datetime.now().isoformat()
        with open(self.log_file, "a") as f:
            f.write(f"[{timestamp}] [{level}] {message}\n")
        logger.info(f"SelfHealer: {message}")

    def _check_if_arch(self) -> bool:
        """Check if the current system is Arch Linux."""
        os_release = Path("/etc/os-release")
        if os_release.exists():
            return "arch" in os_release.read_text().lower()
        return False

    def heal_missing_tool(self, tool_name: str) -> bool:
        """Attempt to install a missing tool based on the current OS."""
        self.log_event(f"Attempting to heal missing tool: {tool_name}", "WARNING")
        
        if self.os_type == "linux":
            return self._heal_linux(tool_name)
        elif self.os_type == "win32":
            return self._heal_windows(tool_name)
        return False

    def _heal_linux(self, tool_name: str) -> bool:
        """Linux-specific repair using arsenal.sh surgical installation."""
        if tool_name in ["apt", "apt-get"] and self.is_arch:
            self.log_event("Intercepted apt-get call on Arch Linux. Suggesting pacman/arsenal.sh.", "WARNING")
            return False

        script_path = self.project_root / "arsenal.sh"
        if script_path.exists():
            try:
                # Use surgical repair: pass the tool name and --yes
                self.log_event(f"Executing surgical repair: ./arsenal.sh --yes {tool_name}")
                
                # First attempt
                cmd = ["bash", str(script_path), "--yes", tool_name]
                result = subprocess.run(cmd, capture_output=True, text=True)
                
                # If it failed due to permission, retry with sudo
                if result.returncode != 0 and any(p in result.stderr.lower() for p in ["permission denied", "root"]):
                    self.log_event(f"Permission denied for arsenal.sh. Retrying with sudo...", "WARNING")
                    subprocess.run(["sudo"] + cmd, check=True, capture_output=True)
                    self.log_event(f"Successfully repaired tool with sudo: {tool_name}")
                    return True
                
                if result.returncode == 0:
                    self.log_event(f"Successfully repaired tool: {tool_name}")
                    return True
                    
            except Exception as e:
                self.log_event(f"Failed to surgically repair '{tool_name}': {e}", "ERROR")
        
        # Fallback to pacman if on Arch
        if self.is_arch:
            try:
                self.log_event(f"Attempting pacman fallback for tool: {tool_name}")
                subprocess.run(["sudo", "pacman", "-S", "--noconfirm", tool_name], check=True, capture_output=True)
                return True
            except Exception as e:
                self.log_event(f"Pacman fallback failed: {e}", "ERROR")

        return False

    def _heal_windows(self, tool_name: str) -> bool:
        """Windows-specific repair using winget or powershell."""
        # This is a stub for cross-platform compatibility
        self.log_event(f"Window tool recovery requested for '{tool_name}' via winget.", "INFO")
        try:
            # Common tools mapping to winget IDs could be added here
            # For now, we try to install the tool_name directly
            subprocess.run(["winget", "install", "--id", tool_name, "--silent", "--accept-package-agreements", "--accept-source-agreements"], check=True)
            return True
        except Exception as e:
            self.log_event(f"Winget recovery failed: {e}", "ERROR")
            return False

    def perform_maintenance(self):
        """Proactive maintenance: cleanup and health checks."""
        self.log_event("Starting proactive maintenance cycle...")
        
        # 1. Cleanup temp files
        tmp_dir = Path.home() / ".shadowclaw" / "tmp"
        if tmp_dir.exists():
            count = 0
            for f in tmp_dir.glob("*"):
                try:
                    if f.is_file():
                        f.unlink()
                        count += 1
                except Exception:
                    pass
            self.log_event(f"Cleaned up {count} temporary files.")

        # 2. Check Docker Health
        try:
            from shadowclaw.core.sys_check import check_docker_compose
            check_docker_compose(self.project_root)
            self.log_event("Docker health check completed.")
        except Exception as e:
            self.log_event(f"Maintenance Docker check failed: {e}", "ERROR")

    def reset_mcp_environment(self, server_name: str):
        """Reset a specific MCP server if it hangs."""
        self.log_event(f"Resetting MCP environment for server: {server_name}", "WARNING")
        if self.agent and hasattr(self.agent, "mcp_manager"):
            try:
                # Disconnect and Reconnect the server
                self.agent.mcp_manager.stop_server(server_name)
                time.sleep(1)
                self.agent.mcp_manager.start_server(server_name)
                # Re-sync tools
                self.agent.sync_mcp_tools()
                self.log_event(f"Successfully reset MCP server: {server_name}")
                return True
            except Exception as e:
                 self.log_event(f"Failed to reset MCP '{server_name}': {e}", "ERROR")
        return False

def get_self_healer(agent=None):
    return SelfHealer(agent)
