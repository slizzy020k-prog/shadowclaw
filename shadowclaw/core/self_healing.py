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
        
        # Strip path if necessary
        clean_name = os.path.basename(tool_name).split(".")[0].lower()
        
        if self.os_type == "linux":
            return self._heal_linux(clean_name)
        elif self.os_type == "win32":
            return self._heal_windows(clean_name)
        return False

    def _heal_linux(self, tool_name: str) -> bool:
        """Linux-specific repair using arsenal.sh or package managers."""
        # 1. Try Arsenal Script first (BlackArch/Arch focus)
        script_path = self.project_root / "arsenal.sh"
        if script_path.exists():
            try:
                self.log_event(f"Executing arsenal repair: ./arsenal.sh --yes {tool_name}")
                # We use sudo --non-interactive to utilize the NOPASSWD bypass
                cmd = ["sudo", "--non-interactive", "bash", str(script_path), "--yes", tool_name]
                subprocess.run(cmd, check=True, capture_output=True)
                self.log_event(f"Successfully repaired tool via arsenal: {tool_name}")
                return True
            except Exception as e:
                self.log_event(f"Arsenal repair failed for '{tool_name}': {e}", "DEBUG")

        # 2. Try native package managers as fallback
        if self.is_arch:
            try:
                self.log_event(f"Attempting pacman repair for: {tool_name}")
                subprocess.run(["sudo", "--non-interactive", "pacman", "-S", "--needed", "--noconfirm", tool_name], check=True, capture_output=True)
                return True
            except Exception: pass
        
        # Check if it's a python package
        try:
            self.log_event(f"Attempting pip repair for: {tool_name}")
            subprocess.run([sys.executable, "-m", "pip", "install", tool_name], check=True, capture_output=True)
            return True
        except Exception: pass

        return False

    def _heal_windows(self, tool_name: str) -> bool:
        """Windows-specific repair using winget, choco, or pip."""
        # Mapping common tools to winget/pip names
        WINDOWS_MAP = {
            "nmap": "Insecure.Nmap",
            "git": "Git.Git",
            "python": "Python.Python.3",
            "docker": "Docker.DockerDesktop",
            "curl": "cURL.cURL",
            "wget": "GNU.Wget",
        }
        
        pkg_id = WINDOWS_MAP.get(tool_name, tool_name)
        
        self.log_event(f"Attempting Windows repair for '{tool_name}' (ID: {pkg_id})")
        
        # 1. Try Winget
        try:
            subprocess.run(["winget", "install", "--id", pkg_id, "--silent", "--accept-package-agreements", "--accept-source-agreements"], check=True, capture_output=True)
            return True
        except Exception: pass
        
        # 2. Try Pip
        try:
            subprocess.run([sys.executable, "-m", "pip", "install", tool_name], check=True, capture_output=True)
            return True
        except Exception: pass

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
                import time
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
