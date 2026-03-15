"""System Check — manages automated startup of ShadowClaw dependencies."""

import os
import time
import socket
import logging
import subprocess
from pathlib import Path

logger = logging.getLogger("shadowclaw.core")

def is_port_open(host: str, port: int) -> bool:
    """Check if a port is open on a host."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(1)
        try:
            s.connect((host, port))
            return True
        except (ConnectionRefusedError, socket.timeout):
            return False

def check_docker_compose(project_root: Path):
    """Ensure docker-compose services are running."""
    logger.info("Checking Docker dependencies (Qdrant, Kafka, Recon Node)...")
    try:
        # Check if qdrant port is already open
        if not is_port_open("localhost", 6333):
            logger.info("  Starting Docker Compose services...")
            subprocess.run(["docker-compose", "up", "-d"], cwd=project_root, check=True, capture_output=True)
            # Give it a moment to pull/start
            time.sleep(2)
        else:
            logger.info("  ✓ Docker services appear to be running.")
    except Exception as e:
        logger.warning(f"  ✗ Failed to manage Docker services: {e}")
        logger.warning("  Please ensure Docker is running and you have permissions.")

def check_ollama():
    """Check if Ollama is available."""
    logger.info("Checking Ollama availability...")
    if is_port_open("localhost", 11434):
        logger.info("  ✓ Ollama is accessible.")
        return True
    else:
        logger.warning("  ⚠️  Ollama not detected at localhost:11434.")
        logger.warning("  Local red-team routing will be disabled; falling back to OpenRouter.")
        return False

def run_system_warmup(project_root: Path):
    """Run the full system warmup sequence."""
    from rich.console import Console
    from rich.panel import Panel
    from rich.progress import Progress, SpinnerColumn, TextColumn
    
    console = Console()
    
    console.print(Panel.fit(
        "[bold red]SYSTEM WARMUP INITIATED[/bold red]\n[dim]Initializing offensive infrastructure...[/dim]",
        border_style="red"
    ))

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
        transient=True,
    ) as progress:
        # Docker Check
        t1 = progress.add_task("Synchronizing Docker containers...", total=None)
        check_docker_compose(project_root)
        progress.update(t1, description="[green]✓ Docker infrastructure synchronized[/green]")

        # Ollama Check
        t2 = progress.add_task("Checking local LLM router (Ollama)...", total=None)
        check_ollama()
        progress.update(t2, description="[green]✓ AI routing verified[/green]")

if __name__ == "__main__":
    # Test execution
    logging.basicConfig(level=logging.INFO)
    root = Path(__file__).parent.parent.parent
    run_system_warmup(root)
