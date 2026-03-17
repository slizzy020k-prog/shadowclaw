"""CLI interface — Rich terminal UI for ShadowClaw."""

import sys
import logging
from pathlib import Path
import site

# Ensure local site-packages is in path for modules like InquirerPy
user_site = site.getusersitepackages()
if user_site not in sys.path:
    sys.path.insert(0, user_site)

from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from rich.text import Text
from rich.theme import Theme
from rich.table import Table
from prompt_toolkit import PromptSession
from prompt_toolkit.history import FileHistory

from .config import Config
from .core.agent import Agent

console = Console(theme=Theme({
    "info": "cyan",
    "warning": "yellow",
    "error": "bold red",
    "success": "bold green",
    "technical": "bold bright_magenta",
    "hacker": "bold bright_green",
}))

# SILENCE LITELLM PROXY NOISE IMMEDIATELY
import os
os.environ["LITELLM_LOG"] = "ERROR"

BANNER = r"""
[bold bright_green]
 ███████╗██╗  ██╗ █████╗ ██████╗  ██████╗ ██╗    ██╗ ██████╗██╗      █████╗ ██╗    ██╗
 ██╔════╝██║  ██║██╔══██╗██╔══██╗██╔═══██╗██║    ██║██╔════╝██║     ██╔══██╗██║    ██║
 ███████╗███████║███████║██║  ██║██║   ██║██║ █╗ ██║██║     ██║     ███████║██║ █╗ ██║
 ╚════██║██╔══██║██╔══██║██║  ██║██║   ██║██║███╗██║██║     ██║     ██╔══██║██║███╗██║
 ███████║██║  ██║██║  ██║██████╔╝╚██████╔╝╚███╔███╔╝╚██████╗███████╗██║  ██║╚███╔███╔╝
 ╚══════╝╚═╝  ╚═╝╚═╝  ╚═╝╚═════╝  ╚═════╝  ╚══╝╚══╝  ╚═════╝╚══════╝╚═╝  ╚═╝ ╚══╝╚══╝
[/bold bright_green]
[dim green]  >_ Autonomous AI Coding & Pentesting Agent[/dim green]
[dim green]  ════════════════════════════════════════════════════════════════════════════════[/dim green]
"""

HELP_TEXT = """
[bold green]S H A D O W C L A W   C O M M A N D S[/]

[hacker]CORE OPERATIONS[/]
  [technical]/help[/]          Show this data-sphere map
  [technical]/status[/]        Terminal diagnostics (session, model, memory)
  [technical]/clear[/]         Wipe session trace
  [technical]/exit[/]          Disconnect from the grid

[hacker]INTEL & TOOLS[/]
  [technical]/models[/]        View active neural nodes
  [technical]/tools[/]         Enumerate available payload modules
  [technical]/mcp[/]           List MCP bridge servers
  [technical]/skills[/]        List Superpowers methodologies
  [technical]/mission[/]       Launch autonomous operation (e.g., /mission hunt bugs)

[hacker]NETWORK & PROVIDERS[/]
  [technical]/ollama[/]        Switch to local neural routing (dual-model)
  [technical]/ollama-status[/] Check local node availability
  [technical]/redteam[/]       Force Red Team offensive mode
  [technical]/general[/]       Force General purpose mode
  [technical]/auto[/]          Resume hybrid auto-routing
  [technical]/openrouter[/]    Switch to OpenRouter cloud uplink
  [technical]/provider[/]      Display active upstream connection

[dim green]────────────────────────────────────────────────────────────────────────────────[/]
[bold cyan]C A P A B I L I T I E S :[/]
• [green]Edit/Create[/] source code across the workspace
• [green]Execute[/] shell commands & security tooling immediately
• [green]Scrape[/] and ingest web data-streams
• [green]Pentest[/] targets using MCP-integrated modules
• [green]Remember[/] architectural patterns and past sessions
"""


def setup_logging(level: str = "INFO"):
    """Configure logging."""
    logging.basicConfig(
        level=getattr(logging, level.upper(), logging.INFO),
        format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
        datefmt="%H:%M:%S",
    )
    # Quiet noisy libs
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("openai").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
    logging.getLogger("sentence_transformers").setLevel(logging.WARNING)
    logging.getLogger("litellm").setLevel(logging.ERROR)
    logging.getLogger("LiteLLM").setLevel(logging.ERROR)
    
    # Also quiet shadowclaw itself for the console if not in debug
    if level.upper() == "DEBUG":
        logging.getLogger("shadowclaw").setLevel(logging.DEBUG)
    else:
        logging.getLogger("shadowclaw").setLevel(logging.INFO)


def run_cli():
    """Main CLI entry point."""
    console.print(BANNER)

    # Load config
    config_dir = Path(__file__).parent.parent
    config = Config(str(config_dir))

    # Check API key
    if not config.openrouter_api_key or config.openrouter_api_key.startswith("sk-or-v1-your"):
        console.print(Panel(
            "[bold red]OpenRouter API key not set![/]\n\n"
            "1. Get a free key at [link]https://openrouter.ai[/link]\n"
            "2. Copy .env.example to .env:\n"
            "   [cyan]cp .env.example .env[/cyan]\n"
            "3. Edit .env and paste your key:\n"
            "   [cyan]OPENROUTER_API_KEY=sk-or-v1-...[/cyan]",
            title="⚠️  Setup Required",
            border_style="red",
        ))
        sys.exit(1)

    setup_logging(config.log_level)

    # Initialize agent
    console.print("  [dim]Initializing agent...[/dim]")
    try:
        agent = Agent(config)
    except Exception as e:
        console.print(f"[error]Failed to initialize agent: {e}[/error]")
        sys.exit(1)

    # Display status
    status_table = Table(show_header=False, box=None, padding=(0, 2))
    status_table.add_row("[technical]Session[/]", f"[cyan]{agent.session_id}[/]")
    status_table.add_row("[technical]Provider[/]", f"[hacker]{agent.active_provider}[/]")
    status_table.add_row("[technical]Qdrant[/]", f"[{'hacker' if agent.qdrant.is_connected else 'warning'}]{'connected' if agent.qdrant.is_connected else 'offline (SQLite only)'}[/]")
    status_table.add_row("[technical]Tools[/]", f"[cyan]{len(agent.tools.tool_names)}[/]")
    
    from rich.box import DOUBLE_EDGE
    console.print(Panel(
        status_table, 
        title="[technical] SYST3M_READY [/]", 
        border_style="bright_green",
        box=DOUBLE_EDGE,
        subtitle="[dim green] Uplink Established [/dim green]"
    ))
    console.print()
    console.print("  [dim green]Ready for input. Type [hacker]/help[/hacker] or use the [hacker]/menu[/hacker].[/dim green]\n")

    # Prompt session with history
    # Use shlex style prompt
    prompt_str = [
        ("class:technical", "🔱 "),
        ("class:hacker", "ShadowClaw"),
        ("", " > ")
    ]
    style = Theme({
        "technical": "bold bright_magenta",
        "hacker": "bold bright_green",
    })
    # Since prompt_toolkit uses its own style system, we'll keep it simple for now
    # and just use the formatted string if possible, or plain text.
    
    history_file = config.data_dir / "prompt_history.txt"
    history_file.parent.mkdir(parents=True, exist_ok=True)
    prompt_session = PromptSession(history=FileHistory(str(history_file)))

    # Main loop
    while True:
        try:
            # We use prompt_toolkit for text input. 
            # To add an interactive selector, we can intercept an empty input or a specific key, 
            # but simpler: let's add a special command "/menu" that triggers a rich choice menu.
            user_input = prompt_session.prompt(
                "🔱 ShadowClaw > ",
            ).strip()
        except (EOFError, KeyboardInterrupt):
            console.print("\n[dim]Goodbye.[/dim]")
            break

        if not user_input:
            continue
            
        if user_input.lower() == "/menu":
            from InquirerPy import inquirer
            from InquirerPy.base.control import Choice
            
            action = inquirer.select(
                message="Select a command:",
                choices=[
                    Choice("/status", "📊 View Status"),
                    Choice("/models", "🧠 View Models"),
                    Choice("/tools", "🔧 View Tools"),
                    Choice("/mcp", "🔌 View MCP Servers"),
                    Choice("/open_ui", "🌐 Open Web Dashboard"),
                    Choice("/clear", "🧹 Clear Memory"),
                    Choice("/exit", "❌ Exit"),
                    Choice("back", "⬅️  Back to prompt")
                ],
                default="/status"
            ).execute()
            
            if action == "back":
                continue
            
            user_input = action

        # ─── Forgiving CLI Alias Translation ───
        alias_map = {
            "help": "/help",
            "status": "/status",
            "models": "/models",
            "tools": "/tools",
            "list tools": "/tools",
            "show tools": "/tools",
            "mcp": "/mcp",
            "mcp tools": "/mcp",
            "list mcp tools": "/mcp",
            "skills": "/skills",
            "list skills": "/skills",
            "show skills": "/skills",
            "clear": "/clear",
            "exit": "/exit",
            "quit": "/exit",
            "ollama": "/ollama",
            "ollama-status": "/ollama-status",
            "redteam": "/redteam",
            "general": "/general",
            "auto": "/auto",
            "openrouter": "/openrouter",
            "provider": "/provider",
        }
        translated_input = alias_map.get(user_input.lower(), user_input)

        # Handle commands
        if translated_input.startswith("/"):
            _handle_command(translated_input, agent, config)
            continue

        # Process through agent
        try:
            with console.status("[bold green]Processing signal...[/bold green]", spinner="arc"):
                response = agent.process(user_input)
            
            console.print()
            try:
                from rich.box import ROUNDED
                console.print(Panel(
                    Markdown(response),
                    title=f"[hacker] SHADOWCLAW_OUTPUT [/] [dim green]via {agent.active_provider}[/dim green]",
                    border_style="bright_green",
                    box=ROUNDED,
                    padding=(1, 2),
                ))
            except Exception:
                # Fallback if markdown rendering fails
                console.print(Panel(
                    response,
                    title=f"[bold green] SHADOWCLAW_PLAIN [/]",
                    border_style="green",
                ))
        except KeyboardInterrupt:
            console.print("\n[warning]Interrupted.[/warning]")
        except Exception as e:
            console.print(f"\n[error]Error: {e}[/error]")


def _handle_command(cmd: str, agent: Agent, config: Config):
    """Handle slash commands."""
    cmd = cmd.lower().strip()

    if cmd == "/help":
        console.print(Markdown(HELP_TEXT))

    elif cmd == "/status":
        console.print(Panel(agent.get_session_info(), title="Status", border_style="cyan"))

    elif cmd == "/models":
        lines = ["[bold]Model Chain:[/]"]
        for i, m in enumerate(config.all_models):
            marker = "→" if i == agent.model_cycler.current_index else " "
            label = "[green](primary)[/]" if i == 0 else f"[dim](fallback {i})[/dim]"
            lines.append(f"  {marker} {m} {label}")
        console.print("\n".join(lines))

    elif cmd == "/tools":
        _display_tools_table(agent)

    elif cmd == "/mcp":
        servers = agent.mcp_manager.get_available_servers()
        if not servers:
            console.print("[dim]No MCP servers configured.[/dim]")
        else:
            for s in servers:
                status = "[green]enabled[/]" if s["enabled"] else "[red]disabled[/]"
                console.print(f"  📡 {s['name']} ({s['display_name']}) — {status}")
                console.print(f"     {s['description']}")

    elif cmd == "/clear":
        agent.messages.clear()
        console.print("[success]Conversation cleared.[/success]")

    elif cmd == "/open_ui":
        import webbrowser
        ui_path = Path(__file__).parent / "ui" / "index.html"
        if ui_path.exists():
            webbrowser.open(f"file://{ui_path.absolute()}")
            console.print(f"[success]Opened Web Dashboard: {ui_path.absolute()}[/success]")
        else:
            console.print(f"[error]UI Dashboard not found at {ui_path.absolute()}[/error]")

    elif cmd == "/ollama":
        result = agent.switch_to_ollama()
        console.print(result)

    elif cmd == "/ollama-status":
        if agent.ollama_router:
            status_map = agent.ollama_router.check_models()
            console.print("[bold]Ollama Model Status:[/]")
            for model, available in status_map.items():
                icon = "[green]✓ pulled[/]" if available else "[red]✗ NOT pulled[/]"
                console.print(f"  {model}: {icon}")
            console.print(f"\n  Routing state: [cyan]{agent.active_provider}[/]")
        else:
            console.print("[dim]Ollama router not initialized. Use /ollama first.[/dim]")

    elif cmd == "/redteam":
        result = agent.force_ollama_model("redteam")
        console.print(result)

    elif cmd == "/general":
        result = agent.force_ollama_model("general")
        console.print(result)

    elif cmd == "/auto":
        result = agent.force_ollama_model(None)
        console.print(result)

    elif cmd == "/openrouter":
        result = agent.switch_to_openrouter()
        console.print(result)

    elif cmd == "/provider":
        console.print(f"  Active: [bold]{agent.active_provider}[/bold]")

    elif cmd in ("/exit", "/quit", "/q"):
        console.print("[dim]Goodbye.[/dim]")
        sys.exit(0)
        
    elif cmd.startswith("/mission"):
        parts = cmd.split(" ", 1)
        if len(parts) < 2:
            console.print("[bold red]Usage: /mission <objective>[/bold red]")
        else:
            objective = parts[1].strip()
            console.print(f"  [dim]🚀 Launching mission: {objective}[/dim]")
            result = agent.tools.execute("start_autonomous_mission", {"objective": objective, "agent": agent})
            console.print(Panel(result, title="Mission Complete", border_style="green"))

    elif cmd == "/skills":
        skills_dir = Path(__file__).parent.parent / "_agent" / "skills"
        if not skills_dir.exists():
            console.print("[error]Skills library not found at _agent/skills/[/error]")
        else:
            table = Table(title="[hacker]SUPERPOWERS_METHODOLOGIES[/]", border_style="bright_magenta")
            table.add_column("Skill", style="technical")
            table.add_column("Status", style="hacker")
            
            for d in sorted(skills_dir.iterdir()):
                if d.is_dir() and (d / "SKILL.md").exists():
                    table.add_row(d.name, "[green]online[/]")
            
            console.print(table)
            console.print("\n  [dim]💡 Use [hacker]consult_skill(name)[/hacker] in-session to follow these patterns.[/dim]")

    else:
        console.print(f"[warning]Unknown command: {cmd}. Type /help for available commands.[/warning]")


def _display_tools_table(agent: Agent):
    """Categorize and display tools in a pretty table."""
    from rich.box import DOUBLE_EDGE
    
    table = Table(
        title="[hacker]TOOL_REGISTRY_COLLECTION[/]",
        caption=f"[technical]{len(agent.tools.tool_names)} total tools available[/]",
        border_style="bright_blue",
        box=DOUBLE_EDGE,
        header_style="bold bright_white"
    )
    
    table.add_column("Category", style="technical", no_wrap=True)
    table.add_column("Tool Name", style="hacker", no_wrap=True)
    table.add_column("Description", style="italic")

    # Heuristic categorization based on tool prefixes or names
    categories = {
        "File Ops": ["read_file", "write_file", "edit_file", "list_directory", "find_files", "search_files", "secure_loot_packager", "dead_drop_sync"],
        "Recon/OSINT": ["port_scan", "enumerate_services", "metadata_analyzer", "hackertarget_search", "crtsh_search", "run_masscan", "run_zmap", "run_whatweb"],
        "C2/Exploit": ["manage_listener", "generate_beacon", "generate_phish_page", "send_phish_campaign", "delegate_remote_task", "check_node_status"],
        "Stealth": ["hide_process", "mask_environment", "scrub_evidence", "obfuscate_python_code"],
        "Core/AI": ["run_command", "ingest_dataset", "search_memory", "recall_session", "scrape_url", "search_scraped_data", "delegate_to_autogen", "analyze_screen", "start_autonomous_mission"],
        "System": ["sync_arsenal_tools"],
        "MCP": ["mcp_list_tools", "mcp_call_tool"],
    }

    # Reverse lookup mirror
    tool_to_cat = {}
    for cat, tools in categories.items():
        for t in tools:
            tool_to_cat[t] = cat

    # Get tools from agent
    all_tools = []
    for schema in agent.tools.schemas:
        func = schema.get("function", {})
        name = func.get("name", "unknown")
        desc = func.get("description", "No description")
        cat = tool_to_cat.get(name, "External/MCP")
        
        # Clean up description (truncate and remove newlines)
        clean_desc = desc.split("\n")[0].strip()
        if len(clean_desc) > 80:
            clean_desc = clean_desc[:77] + "..."
            
        all_tools.append((cat, name, clean_desc))

    # Sort by category then name
    all_tools.sort(key=lambda x: (x[0], x[1]))

    last_cat = None
    for cat, name, desc in all_tools:
        # Avoid repeating category name for visual cleanliness
        display_cat = cat if cat != last_cat else ""
        table.add_row(display_cat, name, desc)
        last_cat = cat

    console.print(table)
    console.print(f"\n  [dim]💡 Pro-tip: Total {len(all_tools)} tools active from local system + HexStrike AI + Kali MCP.[/dim]")


if __name__ == "__main__":
    run_cli()
