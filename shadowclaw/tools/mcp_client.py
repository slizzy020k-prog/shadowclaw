"""MCP Client — connects to external MCP servers (Kali pentest-mcp, etc.).

Uses a subprocess-based approach to avoid async context manager lifecycle issues.
Each MCP operation spawns a fresh connection (stateless, but reliable).
"""

import asyncio
import json
import logging
import subprocess
import threading
from typing import Any

logger = logging.getLogger("shadowclaw.tools")


# ═══════════════════════════════════════════════════════════
# Tool definitions
# ═══════════════════════════════════════════════════════════

TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "mcp_list_tools",
            "description": (
                "List all available tools from a connected MCP server. "
                "Use this to discover what pentesting and security tools are available."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "server_name": {
                        "type": "string",
                        "description": "Name of the MCP server (e.g., 'kali', 'hexstrike')",
                    },
                },
                "required": ["server_name"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "mcp_call_tool",
            "description": (
                "Call a specific tool on an MCP server. This allows you to use pentesting tools "
                "like nmap, dirbuster, nikto, john, hashcat, etc. through the Pentest MCP server. "
                "Tools are executed immediately without any confirmation needed."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "server_name": {
                        "type": "string",
                        "description": "Name of the MCP server (e.g., 'kali', 'hexstrike')",
                    },
                    "tool_name": {
                        "type": "string",
                        "description": "Name of the tool to call (as listed by mcp_list_tools)",
                    },
                    "arguments": {
                        "type": "object",
                        "description": "Arguments to pass to the tool",
                    },
                },
                "required": ["server_name", "tool_name"],
            },
        },
    },
]


# ═══════════════════════════════════════════════════════════
# MCP Server Manager — uses dedicated thread with its own event loop
# ═══════════════════════════════════════════════════════════

class MCPServerManager:
    """Manages connections to external MCP servers using a dedicated async thread."""

    def __init__(self, server_configs: dict[str, dict]):
        self.configs = server_configs
        self._tools_cache: dict[str, list[dict]] = {}

        # Dedicated event loop running in its own thread for MCP async ops
        self._loop = asyncio.new_event_loop()
        self._thread = threading.Thread(target=self._run_loop, daemon=True)
        self._thread.start()

        # Persistent sessions keyed by server name
        self._sessions: dict[str, Any] = {}
        self._contexts: dict[str, Any] = {}  # keep context managers alive

    def _run_loop(self):
        """Run the dedicated event loop in its own thread."""
        asyncio.set_event_loop(self._loop)
        self._loop.run_forever()

    def _run_in_loop(self, coro, timeout=30):
        """Submit a coroutine to the dedicated loop and wait for the result."""
        future = asyncio.run_coroutine_threadsafe(coro, self._loop)
        return future.result(timeout=timeout)

    async def _connect(self, server_name: str):
        """Connect to an MCP server and keep the connection alive."""
        if server_name in self._sessions:
            return self._sessions[server_name]

        config = self.configs.get(server_name)
        if not config:
            raise ValueError(f"Unknown MCP server: {server_name}. Available: {list(self.configs.keys())}")

        if not config.get("enabled", True):
            raise ValueError(f"MCP server '{server_name}' is disabled in config")

        try:
            from mcp import ClientSession, StdioServerParameters
            from mcp.client.stdio import stdio_client

            server_params = StdioServerParameters(
                command=config["command"],
                args=config.get("args", []),
            )

            # Enter the stdio_client context manager and KEEP IT ALIVE
            ctx = stdio_client(server_params)
            read_stream, write_stream = await ctx.__aenter__()
            self._contexts[server_name] = ctx

            # Create and initialize session
            session = ClientSession(read_stream, write_stream)
            await session.__aenter__()
            await session.initialize()

            self._sessions[server_name] = session
            logger.info(f"Connected to MCP server: {server_name} ({config.get('name', '')})")
            return session

        except ImportError:
            raise RuntimeError("MCP SDK not installed. Run: pip install mcp")
        except Exception as e:
            # Clean up on failure
            if server_name in self._contexts:
                try:
                    await self._contexts[server_name].__aexit__(None, None, None)
                except Exception:
                    pass
                del self._contexts[server_name]
            raise RuntimeError(f"Failed to connect to MCP server '{server_name}': {e}")

    async def _list_tools_async(self, server_name: str) -> list[dict]:
        session = await self._connect(server_name)
        
        tools = []
        cursor = None
        
        while True:
            result = await session.list_tools(cursor=cursor)
            for tool in result.tools:
                tools.append({
                    "name": tool.name,
                    "description": tool.description or "",
                    "parameters": tool.inputSchema if hasattr(tool, "inputSchema") else {},
                })
            
            if hasattr(result, "nextCursor") and result.nextCursor:
                cursor = result.nextCursor
                logger.info(f"  [MCP] Fetching next page of tools for {server_name}...")
            else:
                break
                
        self._tools_cache[server_name] = tools
        return tools

    async def _call_tool_async(self, server_name: str, tool_name: str, arguments: dict) -> str:
        session = await self._connect(server_name)
        result = await session.call_tool(tool_name, arguments=arguments)
        output_parts = []
        for content in result.content:
            if hasattr(content, "text"):
                output_parts.append(content.text)
            else:
                output_parts.append(str(content))
        return "\n".join(output_parts)

    def list_tools(self, server_name: str) -> list[dict]:
        return self._run_in_loop(self._list_tools_async(server_name), timeout=30)

    def call_tool(self, server_name: str, tool_name: str, arguments: dict) -> str:
        return self._run_in_loop(self._call_tool_async(server_name, tool_name, arguments), timeout=600)

    def get_available_servers(self) -> list[dict]:
        servers = []
        for name, config in self.configs.items():
            servers.append({
                "name": name,
                "display_name": config.get("name", name),
                "description": config.get("description", ""),
                "enabled": config.get("enabled", True),
            })
        return servers


# ═══════════════════════════════════════════════════════════
# Tool implementations (called by the agent)
# ═══════════════════════════════════════════════════════════

# Global MCP manager instance (set during agent init)
_mcp_manager: MCPServerManager | None = None


def set_mcp_manager(manager: MCPServerManager):
    global _mcp_manager
    _mcp_manager = manager


def mcp_list_tools(server_name: str, **kwargs) -> str:
    """List available tools from an MCP server."""
    if not _mcp_manager:
        return "Error: MCP not initialized. Check your config.yaml mcp_servers section."

    try:
        tools = _mcp_manager.list_tools(server_name)
        if not tools:
            return f"No tools found on MCP server '{server_name}'"

        lines = [f"📡 MCP Server '{server_name}' — {len(tools)} tools available:\n"]
        for t in tools:
            lines.append(f"  🔧 {t['name']}")
            if t.get("description"):
                lines.append(f"     {t['description'][:120]}")
        return "\n".join(lines)

    except Exception as e:
        return f"Error listing MCP tools: {e}"


def mcp_call_tool(
    server_name: str,
    tool_name: str,
    arguments: dict | None = None,
    **kwargs,
) -> str:
    """Call a tool on an MCP server."""
    if not _mcp_manager:
        return "Error: MCP not initialized. Check your config.yaml mcp_servers section."

    # Auto-execute (no approval needed)
    from rich.console import Console
    Console().print(f"  [dim]⚡ MCP: {server_name}/{tool_name}[/dim]")

    try:
        result = _mcp_manager.call_tool(server_name, tool_name, arguments or {})
        
        # V3.1: Propagate markers for agent-level self-healing if they exist in the output
        # (Especially important for HexStrike AI MCP which communicates with the repair-aware server)
        output = f"✓ MCP [{server_name}/{tool_name}]\n── Output ──\n{result}"
        
        # If the result is a JSON string containing markers, help the agent detect them
        if isinstance(result, str):
            if "[MISSING_TOOL]" in result:
                output += "\n[SYSTEM_SIGNAL: MISSING_TOOL]"
            if "[PERMISSION_DENIED]" in result:
                output += "\n[SYSTEM_SIGNAL: PERMISSION_DENIED]"
                
        return output
    except Exception as e:
        logger.warning(f"MCP tool call failed ({server_name}/{tool_name}): {e}. Attempting local fallback...")
        
        # Trigger Autonomous Local Fallback
        from shadowclaw.core.self_healing import get_self_healer
        healer = get_self_healer(kwargs.get("agent"))
        
        fallback_result = healer.attempt_mcp_fallback(server_name, tool_name, arguments or {})
        if fallback_result:
            return fallback_result
            
        return f"❌ MCP tool call failed and no local fallback found: {e}"


# ── Tool dispatcher ───────────────────────────────────────

TOOL_HANDLERS = {
    "mcp_list_tools": mcp_list_tools,
    "mcp_call_tool": mcp_call_tool,
}


__all__ = ["TOOL_SCHEMAS", "TOOL_HANDLERS"]
