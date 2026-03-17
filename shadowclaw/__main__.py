import argparse
import multiprocessing
import sys
import time
import warnings

# Suppress persistent RequestsDependencyWarning about urllib3/chardet mismatch
warnings.filterwarnings("ignore", message=".*urllib3.*or chardet.*doesn't match a supported version!")

from rich.console import Console
from rich.table import Table

console = Console()



def display_system_status(port: int):
    """Check and display the status of all sub-services."""
    from .config import Config
    from .utils.helpers import check_server_health

    config = Config()
    table = Table(
        title="System Status",
        show_header=True,
        header_style="bold cyan",
        border_style="cyan",
        expand=False,
    )
    table.add_column("Service", style="bold")
    table.add_column("Status", justify="center")
    table.add_column("Endpoint", style="dim")

    # 1. API Server
    api_ok = check_server_health(f"http://localhost:{port}/api/status")
    api_status = "[bold green]● ONLINE[/]" if api_ok else "[bold yellow]◐ BOOTING[/]"
    table.add_row("🛰️  API Server", api_status, f"http://localhost:{port}")

    # 2. Qdrant
    qdrant_ok = check_server_health(f"http://{config.qdrant_host}:{config.qdrant_port}/health")
    qdrant_status = "[bold green]● ONLINE[/]" if qdrant_ok else "[bold red]● OFFLINE[/]"
    table.add_row("🧠  Qdrant", qdrant_status, f"{config.qdrant_host}:{config.qdrant_port}")

    # 3. Ollama
    ollama_ok = check_server_health(config.ollama_base_url)
    ollama_status = "[bold green]● ONLINE[/]" if ollama_ok else "[bold red]● OFFLINE[/]"
    table.add_row("🔴  Ollama", ollama_status, config.ollama_base_url)

    console.print()
    console.print(table)
    console.print()


def main():
    parser = argparse.ArgumentParser(description="ShadowClaw - Autonomous Tactical Orchestrator")
    parser.add_argument("--server", action="store_true", help="Run only the API server")
    parser.add_argument("--cli", action="store_true", help="Run only the CLI (no background API)")
    parser.add_argument("--port", type=int, default=8080, help="Port for the API server (default: 8080)")
    parser.add_argument("--no-api", action="store_true", help="Disable the background API server")

    args = parser.parse_args()

    if args.server:
        console.print(f"[bold cyan][*] Starting ShadowClaw API Server on port {args.port}...[/]")
        from .api.server import start_server
        start_server(port=args.port)
        return

    if args.cli:
        from .cli import run_cli
        run_cli()
        return

    # Default Mode: Background API Server + Foreground CLI
    if not args.no_api:
        from .api.server import start_server_background
        server_process = multiprocessing.Process(
            target=start_server_background,
            args=(args.port,),
            daemon=True
        )
        server_process.start()
        # Give the server time to bind
        time.sleep(2.5)
        display_system_status(args.port)

    from .cli import run_cli
    run_cli()


if __name__ == "__main__":
    # Use 'spawn' only on Windows/macOS; Linux 'fork' is faster and avoids attribute errors for local targets
    if sys.platform == "win32":
        try:
            multiprocessing.set_start_method("spawn", force=True)
        except RuntimeError:
            pass
    main()
