"""Tool Registry — discovers and dispatches all agent tools."""

import logging
from typing import Any, Callable

from ..tools import file_ops, command_exec, web_scraper, mcp_client, memory_search
from .autogen_worker import AutoGenSwarm

logger = logging.getLogger("shadowclaw.core")


class ToolRegistry:
    """Central registry of all tools the agent can use."""

    def __init__(self):
        self._schemas: list[dict] = []
        self._handlers: dict[str, Callable] = {}
        self._context: dict[str, Any] = {}  # shared context injected into tool calls

    def register_module_tools(self, schemas: list[dict], handlers: dict[str, Callable]):
        """Register tools from a module."""
        self._schemas.extend(schemas)
        self._handlers.update(handlers)

    def set_context(self, **kwargs):
        """Set shared context that gets passed to all tool handlers."""
        self._context.update(kwargs)

    def register_all_defaults(self):
        """Register all built-in tools."""
        self.register_module_tools(file_ops.TOOL_SCHEMAS, file_ops.TOOL_HANDLERS)
        self.register_module_tools(command_exec.TOOL_SCHEMAS, command_exec.TOOL_HANDLERS)
        self.register_module_tools(web_scraper.TOOL_SCHEMAS, web_scraper.TOOL_HANDLERS)
        self.register_module_tools(mcp_client.TOOL_SCHEMAS, mcp_client.TOOL_HANDLERS)
        self.register_module_tools(memory_search.TOOL_SCHEMAS, memory_search.TOOL_HANDLERS)
        
        # Register AutoGen dynamic tool
        autogen_schema = [{
            "type": "function",
            "function": {
                "name": "delegate_to_autogen",
                "description": "Delegate a complex coding or execution objective to the internal AutoGen agent swarm. They will write and run code until the objective is met.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "objective": {"type": "string", "description": "The complex task for the swarm to complete"}
                    },
                    "required": ["objective"]
                }
            }
        }]
        
        # We need config context for AutoGenSwarm
        def handle_autogen(objective: str, config: Any = None, **kwargs):
            if not config:
                return "Error: Agent Config not provided in context."
            swarm = AutoGenSwarm(config)
            return swarm.run_task(objective)
            
        self.register_module_tools(autogen_schema, {"delegate_to_autogen": handle_autogen})
        
        logger.info(f"Registered {len(self._handlers)} tools: {list(self._handlers.keys())}")
    @property
    def schemas(self) -> list[dict]:
        """Get all tool schemas for the LLM."""
        return self._schemas

    @property
    def tool_names(self) -> list[str]:
        return list(self._handlers.keys())

    def execute(self, tool_name: str, arguments: dict[str, Any]) -> str:
        """Execute a tool by name with arguments."""
        handler = self._handlers.get(tool_name)
        if not handler:
            return f"Error: Unknown tool '{tool_name}'. Available: {self.tool_names}"

        # Merge shared context into arguments
        merged_args = {**self._context, **arguments}

        try:
            result = handler(**merged_args)
            return str(result) if result is not None else "(no output)"
        except TypeError as e:
            # Handle unexpected arguments gracefully
            logger.warning(f"Tool {tool_name} TypeError: {e}")
            try:
                result = handler(**arguments)
                return str(result) if result is not None else "(no output)"
            except Exception as e2:
                return f"Error executing {tool_name}: {e2}"
        except Exception as e:
            logger.error(f"Tool {tool_name} error: {e}")
            return f"Error executing {tool_name}: {e}"

    def get_tools_summary(self) -> str:
        """Human-readable summary of all tools."""
        lines = [f"🔧 {len(self._handlers)} tools available:\n"]
        for schema in self._schemas:
            func = schema.get("function", {})
            name = func.get("name", "?")
            desc = func.get("description", "")[:100]
            lines.append(f"  • {name}: {desc}")
        return "\n".join(lines)
