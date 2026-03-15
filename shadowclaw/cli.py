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
}))

BANNER = r"""
[bold cyan]
 ███████╗██╗  ██╗ █████╗ ██████╗  ██████╗ ██╗    ██╗ ██████╗██╗      █████╗ ██╗    ██╗
 ██╔════╝██║  ██║██╔══██╗██╔══██╗██╔═══██╗██║    ██║██╔════╝██║     ██╔══██╗██║    ██║
 ███████╗███████║███████║██║  ██║██║   ██║██║ █╗ ██║██║     ██║     ███████║██║ █╗ ██║
 ╚════██║██╔══██║██╔══██║██║  ██║██║   ██║██║███╗██║██║     ██║     ██╔══██║██║███╗██║
 ███████║██║  ██║██║  ██║██████╔╝╚██████╔╝╚███╔███╔╝╚██████╗███████╗██║  ██║╚███╔███╔╝
 ╚══════╝╚═╝  ╚═╝╚═╝  ╚═╝╚═════╝  ╚═════╝  ╚══╝╚══╝  ╚═════╝╚══════╝╚═╝  ╚═╝ ╚══╝╚══╝
[/bold cyan]
[dim]  Autonomous AI Coding & Pentesting Agent[/dim]
[dim]  ═══════════════════════════════════════[/dim]
"""

HELP_TEXT = """
**ShadowClaw Commands:**
| Command | Description |
|---------|-------------|
| `/help` | Show this help message |
| `/status` | Show agent status (session, model, memory) |
| `/models` | Show available models |
| `/tools` | List all available tools |
| `/mcp` | List MCP servers |
| `/ollama` | Switch to local Ollama (dual-model auto-routing) |
| `/ollama-status` | Show Ollama model availability |
| `/redteam` | Force all requests to Red Team model |
| `/general` | Force all requests to General model |
| `/auto` | Re-enable auto keyword-based routing |
| `/openrouter` | Switch to OpenRouter (cloud models) |
| `/provider` | Show active LLM provider |
| `/clear` | Clear conversation history |
| `/exit` | Exit ShadowClaw |

**Capabilities:**
- Ask me to **edit files**, **read code**, or **write new code**
- Ask me to **run commands** (nmap, scripts, etc.) — I'll execute them immediately
- Ask me to **scrape websites** and I'll remember the content
- Ask me to **pentest a target** and I'll use MCP tools
- I **remember** past conversations and can reference them

**Hybrid Auto-Routing System:**
- ☁️ **Primary**: OpenRouter (`qwen/qwen3-coder:free` default) — handles all standard requests fast
- 🔴 **Fallback**: Ollama (`f0rc3ps/nu11secur1tyAIRedTeam`) — handles exploit/offensive security queries automatically
- Use `/redteam` or `/general` to force a specific local model, or `/auto` to resume hybrid routing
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
    status_table.add_row("[dim]Session[/]", f"[cyan]{agent.session_id}[/]")
    status_table.add_row("[dim]Provider[/]", f"[green]{agent.active_provider}[/]")
    status_table.add_row("[dim]Qdrant[/]", f"[{'green' if agent.qdrant.is_connected else 'yellow'}]{'connected' if agent.qdrant.is_connected else 'offline (SQLite only)'}[/]")
    status_table.add_row("[dim]Tools[/]", f"[cyan]{len(agent.tools.tool_names)}[/]")
    console.print(status_table)
    console.print()
    console.print("  [dim]Type /help for commands, or start chatting.[/dim]\n")

    # Prompt session with history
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
                "\n🔱 ShadowClaw > ",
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

        # Handle commands
        if user_input.startswith("/"):
            _handle_command(user_input, agent, config)
            continue

        # Process through agent
        try:
            response = agent.process(user_input)
            console.print()
            try:
                console.print(Panel(
                    Markdown(response),
                    title=f"[bold cyan]ShadowClaw[/] [dim]({agent.active_provider})[/dim]",
                    border_style="cyan",
                    expand=True,
                    padding=(1, 2),
                ))
            except Exception:
                # Fallback if markdown rendering fails
                console.print(Panel(
                    response,
                    title=f"[bold cyan]ShadowClaw[/]",
                    border_style="cyan",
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
        console.print(agent.tools.get_tools_summary())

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

    else:
        console.print(f"[warning]Unknown command: {cmd}. Type /help for available commands.[/warning]")
