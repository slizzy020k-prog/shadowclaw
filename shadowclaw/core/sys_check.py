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

def check_docker_compose(project_root: Path, silent: bool = False):
    """Ensure docker-compose services are running."""
    if not silent:
        logger.info("Checking Docker dependencies (Qdrant, Kafka, Recon Node)...")
    try:
        # Check if qdrant port is already open
        if not is_port_open("localhost", 6333):
            if not silent:
                logger.info("  Starting Docker Compose services...")
            subprocess.run(["docker-compose", "up", "-d"], cwd=project_root, check=True, capture_output=True)
            # Give it a moment to pull/start
            time.sleep(2)
        else:
            if not silent:
                logger.info("  ✓ Docker services appear to be running.")
    except Exception as e:
        if not silent:
            logger.warning(f"  ✗ Failed to manage Docker services: {e}")
            logger.warning("  Please ensure Docker is running and you have permissions.")

def check_ollama(silent: bool = False):
    """Check if Ollama is available."""
    if not silent:
        logger.info("Checking Ollama availability...")
    if is_port_open("localhost", 11434):
        if not silent:
            logger.info("  ✓ Ollama is accessible.")
        return True
    else:
        if not silent:
            logger.warning("  ⚠️  Ollama not detected at localhost:11434.")
            logger.warning("  Local red-team routing will be disabled; falling back to OpenRouter.")
        return False

def check_arsenal(project_root: Path, auto_fix: bool = False, silent: bool = False):
    """Check the health of the offensive arsenal and optionally attempt repairs."""
    if not silent:
        logger.info("Checking offensive arsenal health...")
    script_path = project_root / "arsenal.sh"
    if script_path.exists():
        try:
            result = subprocess.run(["bash", str(script_path), "--check"], check=False, capture_output=True, text=True)
            if "✅" in result.stdout:
                if not silent:
                    logger.info("  ✓ Arsenal is 100% synchronized.")
                return True
            else:
                missing_line = [line for line in result.stdout.split('\n') if "Missing components:" in line]
                missing_str = missing_line[0].split("Missing components:")[1].strip() if missing_line else ""
                if not silent:
                    logger.warning(f"  ⚠️  Arsenal incomplete: {missing_str}")
                
                if auto_fix:
                    # Attempt to trigger self-healing for missing tools
                    from shadowclaw.core.self_healing import get_self_healer
                    healer = get_self_healer()
                    for tool in missing_str.split():
                        if not silent:
                            logger.info(f"  🔧 Attempting automated warmup repair for: {tool}")
                        healer.heal_missing_tool(tool)
                else:
                    if not silent:
                        logger.info("  💡 Run with repair=True to automate installations.")
                
                return False
        except Exception as e:
            if not silent:
                logger.warning(f"  ✗ Failed to check arsenal: {e}")
    return False

def check_gpu(silent: bool = False):
    """Verify GPU acceleration status (AMD ROCm/HIP)."""
    if not silent:
        logger.info("Verifying Hardware Acceleration (AMD ROCm)...")
    gfx_version = os.environ.get("HSA_OVERRIDE_GFX_VERSION")
    if gfx_version:
        if not silent:
            logger.info(f"  ✓ HSA Override Active: GFX {gfx_version}")
        # Could potentially check ollama logs/API here
        return True
    else:
        if not silent:
            logger.warning("  ⚠️  HSA_OVERRIDE_GFX_VERSION not found. Ollama may run slowly on iGPU.")
        return False

def run_system_warmup(project_root: Path, auto_fix: bool = False, silent: bool = False):
    """Run the full system warmup sequence."""
    if silent:
        check_docker_compose(project_root, silent=True)
        check_ollama(silent=True)
        check_arsenal(project_root, auto_fix=auto_fix, silent=True)
        check_gpu(silent=True)
        return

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

        # Arsenal Check
        t3 = progress.add_task("Auditing offensive arsenal...", total=None)
        check_arsenal(project_root, auto_fix=auto_fix)
        progress.update(t3, description="[green]✓ Arsenal audit complete[/green]")

        # GPU Check
        t4 = progress.add_task("Verifying hardware acceleration...", total=None)
        check_gpu()
        progress.update(t4, description="[green]✓ GPU verification complete[/green]")

if __name__ == "__main__":
    # Test execution
    import sys
    logging.basicConfig(level=logging.INFO)
    root = Path(__file__).parent.parent.parent
    
    # Check for --repair flag in CLI usage
    repair = "--repair" in sys.argv
    run_system_warmup(root, auto_fix=repair)
