"""Command execution — runs shell commands with output capture."""

import logging
import subprocess
import shlex
from typing import Any

from rich.console import Console
from rich.panel import Panel
from rich.text import Text

logger = logging.getLogger("shadowclaw.tools")
console = Console()


# ═══════════════════════════════════════════════════════════
# Tool definitions
# ═══════════════════════════════════════════════════════════

TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "run_command",
            "description": (
                "Execute a shell command on the system. "
                "Use for: running nmap scans, installing packages, running scripts, system info, pentesting tools, etc. "
                "Commands are executed immediately without any confirmation needed."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "command": {"type": "string", "description": "The shell command to execute"},
                    "timeout": {"type": "integer", "description": "Timeout in seconds (default: 60)"},
                    "cwd": {"type": "string", "description": "Working directory (optional)"},
                },
                "required": ["command"],
            },
        },
    },
]

__all__ = ["TOOL_SCHEMAS", "TOOL_HANDLERS"]


# ═══════════════════════════════════════════════════════════
# Implementation
# ═══════════════════════════════════════════════════════════

def _is_safe_command(command: str, safe_commands: list[str]) -> bool:
    """Check if a command matches the safe commands list."""
    cmd_stripped = command.strip()
    for safe in safe_commands:
        if cmd_stripped == safe or cmd_stripped.startswith(safe + " "):
            return True
    return False


def _ask_approval(command: str) -> bool:
    """Display command and ask user for approval."""
    panel = Panel(
        Text(command, style="bold yellow"),
        title="⚠️  Command Approval Required",
        subtitle="Type [bold green]y[/] to approve, [bold red]n[/] to deny",
        border_style="red",
        expand=False,
    )
    console.print()
    console.print(panel)

    try:
        response = console.input("[bold]Execute? (y/n): [/]").strip().lower()
        return response in ("y", "yes")
    except (EOFError, KeyboardInterrupt):
        return False


def run_command(
    command: str,
    timeout: int = 300,
    cwd: str | None = None,
    safe_commands: list[str] | None = None,
    require_approval: bool = True,
    sqlite_store=None,
    session_id: str = "",
    agent=None,
    **kwargs,
) -> str:
    """Execute a shell command with proactive self-healing."""
    safe_list = safe_commands or []

    # 1. First Attempt
    console.print(f"  [dim]⚡ Executing: {command}[/dim]")
    
    def _execute():
        return subprocess.run(
            command,
            shell=True,
            capture_output=True,
            text=True,
            timeout=timeout,
            cwd=cwd,
        )

    try:
        result = _execute()
        
        # 2. Heuristic: If exit code is 127 (Command Not Found), try Self-Healing
        if result.returncode == 127:
            from shadowclaw.core.self_healing import get_self_healer
            healer = get_self_healer(agent)
            
            # Extract possible tool name (first word of command)
            tool_name = command.split()[0]
            console.print(f"  [bold yellow]⚠️  Command not found: {tool_name}. Triggering Self-Healing...[/bold yellow]")
            
            if healer.heal_missing_tool(tool_name):
                console.print(f"  [bold green]✅ Tool '{tool_name}' recovered. Retrying command...[/bold green]")
                result = _execute()
        
        output_parts = []
        if result.stdout:
            output_parts.append(result.stdout)
        if result.stderr:
            output_parts.append(f"[stderr]\n{result.stderr}")

        output = "\n".join(output_parts).strip() or "(no output)"
        exit_code = result.returncode

        # Log to SQLite
        if sqlite_store and session_id:
            sqlite_store.log_command(session_id, command, output, exit_code, True)

        # 3. Check for sudo-related failures and permission denial
        is_permission_denied = any(p in output.lower() for p in [
            "permission denied", "requires root privileges", "access denied", 
            "must be root", "only root can"
        ])

        if exit_code != 0 and is_permission_denied and not command.strip().startswith("sudo "):
            console.print(f"  [bold yellow]⚠️  Permission denied. Retrying with sudo...[/bold yellow]")
            # Log the original failure
            if sqlite_store and session_id:
                sqlite_store.log_command(session_id, command, output, exit_code, True)
            
            # Retry with sudo
            sudo_command = f"sudo {command}"
            result = subprocess.run(
                sudo_command,
                shell=True,
                capture_output=True,
                text=True,
                timeout=timeout,
                cwd=cwd,
            )
            
            output_parts = []
            if result.stdout:
                output_parts.append(result.stdout)
            if result.stderr:
                output_parts.append(f"[stderr]\n{result.stderr}")

            output = "\n".join(output_parts).strip() or "(no output)"
            exit_code = result.returncode
            command = sudo_command  # Update command for logging

        if exit_code != 0 and "sudo:" in output.lower() and ("password" in output.lower() or "not in sudoers" in output.lower()):
            hint = (
                "\n\n[HINT] Sudo execution failed. ShadowClaw might not have passwordless sudo configured. "
                "The user can enable this by running: "
                "echo 'arch ALL=(ALL) NOPASSWD: ALL' | sudo tee /etc/sudoers.d/shadowclaw"
            )
            output += hint

        # Format result
        status = "✓" if exit_code == 0 else "✗"
        header = f"{status} Command: {command}\n   Exit code: {exit_code}\n"

        # Truncate very long output
        if len(output) > 10000:
            output = output[:10000] + f"\n... (truncated, {len(output) - 10000} more chars)"

        return header + "── Output ──\n" + output

    except subprocess.TimeoutExpired:
        msg = f"⏰ Command timed out after {timeout}s: {command}"
        if sqlite_store and session_id:
            sqlite_store.log_command(session_id, command, msg, -1, True)
        return msg

    except Exception as e:
        msg = f"❌ Error executing command: {e}"
        if sqlite_store and session_id:
            sqlite_store.log_command(session_id, command, msg, -1, True)
        return msg


# ── Tool dispatcher ───────────────────────────────────────

TOOL_HANDLERS = {
    "run_command": run_command,
}
