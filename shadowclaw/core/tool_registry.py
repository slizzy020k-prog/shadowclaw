"""Tool Registry — auto-discovers and dispatches all agent tools."""

import importlib
import logging
import pkgutil
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FutureTimeout
from pathlib import Path
from typing import Any, Callable

logger = logging.getLogger("shadowclaw.core")

# Default timeout for tool execution (seconds)
DEFAULT_TOOL_TIMEOUT = 120

# Tools that are allowed longer timeouts (e.g., nmap scans, web scraping)
EXTENDED_TIMEOUT_TOOLS = {
    "run_command": 600,
    "scrape_url": 300,
    "delegate_to_autogen": 900,
    "start_autonomous_mission": 1200,
    "port_scan": 600,
    "enumerate_services": 300,
    "hackertarget_search": 60,
    "crtsh_search": 120,
    "mcp_call_tool": 600,
    "mcp_list_tools": 180,
}

# Keywords that trigger extended timeouts (300s+) regardless of tool name
OFFENSIVE_KEYWORDS = ["scan", "enum", "brute", "crawl", "scrape", "search", "payload"]


class ToolRegistry:
    """Central registry of all tools the agent can use."""

    def __init__(self):
        self._schemas: list[dict] = []
        self._handlers: dict[str, Callable] = {}
        self._context: dict[str, Any] = {}

    def register_module_tools(self, schemas: list[dict], handlers: dict[str, Callable]):
        """Register tools from a module."""
        # Validate that each schema has a corresponding handler
        schema_names = [s.get("function", {}).get("name") for s in schemas if s.get("type") == "function"]
        for name in schema_names:
            if name and name not in handlers:
                logger.warning(f"Registration validation failed: Schema '{name}' has no corresponding handler.")
                
        # Deduplicate schemas: don't add if already present in _handlers or _schemas names
        new_schemas = []
        for s in schemas:
            name = s.get("function", {}).get("name")
            if name and name in self._handlers:
                # Update existing schema if needed (or just skip to avoid duplicates)
                continue
            new_schemas.append(s)

        self._schemas.extend(new_schemas)
        self._handlers.update(handlers)

    def register_external_tool(self, schema: dict, handler: Callable):
        """Register a single external tool (e.g. from MCP)."""
        name = schema.get("function", {}).get("name")
        if not name:
            return
        
        # Avoid duplicate registration
        if name in self._handlers:
            self._handlers[name] = handler # Update handler
            return

        self._schemas.append(schema)
        self._handlers[name] = handler

    def set_context(self, **kwargs):
        """Set shared context that gets passed to all tool handlers."""
        self._context.update(kwargs)

    def auto_discover(self):
        """
        Auto-discover all tool modules in shadowclaw/tools/.
        
        Any module that exports TOOL_SCHEMAS (list) and TOOL_HANDLERS (dict)
        will be automatically registered. This means adding a new tool is 
        just creating a single file — no other edits needed.
        """
        tools_package_path = Path(__file__).parent.parent / "tools"
        tools_package = "shadowclaw.tools"

        discovered_count = 0

        for finder, module_name, is_pkg in pkgutil.iter_modules([str(tools_package_path)]):
            if module_name.startswith("_"):
                continue  # skip __init__, __pycache__, etc.

            full_module_name = f"{tools_package}.{module_name}"
            try:
                mod = importlib.import_module(full_module_name)
                schemas = getattr(mod, "TOOL_SCHEMAS", None)
                handlers = getattr(mod, "TOOL_HANDLERS", None)

                if schemas and handlers:
                    self.register_module_tools(schemas, handlers)
                    tool_names = list(handlers.keys())
                    logger.debug(f"Auto-discovered {full_module_name}: {tool_names}")
                    discovered_count += len(tool_names)
            except Exception as e:
                logger.warning(f"Skipping {full_module_name}: {e}")

        logger.info(f"Auto-discovered {discovered_count} tools from {tools_package}")

    def register_special_tools(self, config: Any = None):
        """Register tools that require special setup (AutoGen, Vision, Mission)."""
        from shadowclaw.tools import vision_tool, stealth_tools
        from shadowclaw.core.swarm_controller import MissionRegime

        # AutoGen delegation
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

        def handle_autogen(objective: str, agent: Any = None, **kwargs):
            if not agent:
                return "Error: Agent context not provided for swarm."
            mission = agent.swarm.create_mission(objective, regime=MissionRegime.SWARM)
            return agent.swarm.run_mission(mission.id)

        self.register_module_tools(autogen_schema, {"delegate_to_autogen": handle_autogen})

        # Vision Tool
        vision_schema = [{
            "type": "function",
            "function": {
                "name": "analyze_screen",
                "description": "Capture the current full screen and analyze it with a vision model. Use this to 'see' what is on the desktop or in the browser.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "prompt": {"type": "string", "description": "What to look for or analyze in the screenshot."},
                        "model": {"type": "string", "description": "Optional: vision model override. If not provided, uses 'vision_model' from config.yaml."}
                    },
                    "required": ["prompt"]
                }
            }
        }]
        self.register_module_tools(vision_schema, {"analyze_screen": vision_tool.capture_screen_and_analyze})

        # Stealth Tools (schemas are inline because they wrap raw functions)
        stealth_schema = [
            {
                "type": "function",
                "function": {
                    "name": "scrub_evidence",
                    "description": "Clean up traces of activity, including bash history and temporary workspace files.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "level": {"type": "string", "enum": ["standard", "deep"], "description": "Cleanup depth."}
                        }
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "obfuscate_python_code",
                    "description": "Apply basic evasion/obfuscation to an existing Python script file.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "script_path": {"type": "string", "description": "Path to the .py file to obfuscate."}
                        },
                        "required": ["script_path"]
                    }
                }
            }
        ]
        self.register_module_tools(stealth_schema, {
            "scrub_evidence": stealth_tools.scrub_evidence,
            "obfuscate_python_code": stealth_tools.obfuscate_python_code
        })

        # Mission Tool
        mission_schema = [{
            "type": "function",
            "function": {
                "name": "start_autonomous_mission",
                "description": "Start a fully autonomous multi-step mission to achieve a high-level objective.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "objective": {"type": "string", "description": "The mission goal."}
                    },
                    "required": ["objective"]
                }
            }
        }]

        def handle_mission(objective: str, agent: Any = None, **kwargs):
            if not agent:
                return "Error: Agent context not provided for mission."
            mission = agent.swarm.create_mission(objective, regime=MissionRegime.SOLO)
            return agent.swarm.run_mission(mission.id)

        self.register_module_tools(mission_schema, {"start_autonomous_mission": handle_mission})

        logger.info(f"Registered {len(self._handlers)} total tools: {list(self._handlers.keys())}")

    @property
    def schemas(self) -> list[dict]:
        """Get all tool schemas for the LLM."""
        return self._schemas

    @property
    def tool_names(self) -> list[str]:
        return list(self._handlers.keys())

    def execute(self, tool_name: str, arguments: dict[str, Any]) -> str:
        """
        Execute a tool by name with arguments.
        
        All tool executions are wrapped in a thread-based timeout to prevent
        hung tools from freezing the entire agent.
        """
        handler = self._handlers.get(tool_name)
        if handler is None:
            return f"Error: Unknown tool '{tool_name}'. Available: {self.tool_names}"
            
        executable_handler = handler

        # Determine timeout for this tool
        timeout = EXTENDED_TIMEOUT_TOOLS.get(tool_name, DEFAULT_TOOL_TIMEOUT)
        
        # Heuristic: If tool name or arguments contain offensive keywords, give it more rope
        tool_content = (tool_name + str(arguments)).lower()
        if any(kw in tool_content for kw in OFFENSIVE_KEYWORDS) and timeout < 300:
            logger.info(f"Boosting timeout for offensive-aligned tool: {tool_name}")
            timeout = 600

        # Merge shared context into arguments
        merged_args = {**self._context, **arguments}

        def _run():
            try:
                # ── Robust Argument Filtering ──
                # Only pass arguments that the handler actually accepts.
                # This prevents crashes when tools aren't built to handle agent context.
                import inspect
                sig = inspect.signature(executable_handler)
                has_kwargs = any(p.kind == p.VAR_KEYWORD for p in sig.parameters.values())
                
                if has_kwargs:
                    filtered_args = merged_args
                else:
                    filtered_args = {
                        k: v for k, v in merged_args.items() 
                        if k in sig.parameters
                    }
                
                result = executable_handler(**filtered_args)
                return str(result) if result is not None else "(no output)"
            except Exception as e:
                # 1. Detect missing tool failure
                error_str = str(e).lower()
                is_missing = any(hint in error_str for hint in ["not found", "no such file", "filenotfound"])
                
                if is_missing:
                    # 2. Trigger Autonomous Repair
                    from shadowclaw.core.self_healing import get_self_healer
                    healer = get_self_healer(self._context.get("agent"))
                    
                    # Try to heal the tool (using tool_name as a hint)
                    logger.warning(f"Tool execution failed: {tool_name}. Attempting autonomous repair...")
                    if healer.heal_missing_tool(tool_name):
                        logger.info(f"Repair successful for {tool_name}. Retrying execution...")
                        try:
                            result = executable_handler(**merged_args)
                            return str(result) if result is not None else "(no output)"
                        except Exception as e_retry:
                            return f"Error executing {tool_name} after repair: {e_retry}"
                
                return f"Error executing {tool_name}: {e}"

        # Execute with timeout
        with ThreadPoolExecutor(max_workers=1) as executor:
            future = executor.submit(_run)
            try:
                result = future.result(timeout=timeout)
                return result
            except FutureTimeout:
                logger.error(f"Tool {tool_name} timed out after {timeout}s")
                return f"⏰ Error: Tool '{tool_name}' timed out after {timeout} seconds."
            except Exception as e:
                logger.error(f"Tool {tool_name} error: {e}")
                return f"Error executing {tool_name}: {e}"
                
        return f"Error executing {tool_name}: executor failed to return."

    def get_tools_summary(self) -> str:
        """Human-readable summary of all tools."""
        lines = [f"🔧 {len(self._handlers)} tools available:\n"]
        for schema in self._schemas:
            func = schema.get("function", {})
            name = func.get("name", "?")
            desc = func.get("description", "")[:100]
            lines.append(f"  • {name}: {desc}")
        return "\n".join(lines)
