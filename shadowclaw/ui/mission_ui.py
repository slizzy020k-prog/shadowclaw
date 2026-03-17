"""Mission UI — Rich terminal dashboard for autonomous missions."""

import logging
from rich.console import Console
from rich.layout import Layout
from rich.panel import Panel
from rich.live import Live
from rich.table import Table
from rich.text import Text
from datetime import datetime

logger = logging.getLogger("shadowclaw.ui")

class MissionDashboard:
    """Live dashboard for tracking autonomous missions."""
    
    def __init__(self, mission_objective: str):
        self.console = Console()
        self.objective = mission_objective
        self.logs = []
        self.agents_status = {
            "Commander": "Idle",
            "Scout": "Idle",
            "Infiltrator": "Idle",
            "Ghost": "Idle"
        }
        self.start_time = datetime.now()

    def add_log(self, message: str):
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.logs.append(f"[grey70]{timestamp}[/grey70] {message}")
        if len(self.logs) > 15:
            self.logs.pop(0)

    def update_agent(self, agent: str, status: str):
        if agent in self.agents_status:
            self.agents_status[agent] = status

    def _make_layout(self) -> Layout:
        layout = Layout()
        layout.split_column(
            Layout(name="header", size=3),
            Layout(name="main"),
            Layout(name="footer", size=3)
        )
        layout["main"].split_row(
            Layout(name="agents", ratio=1),
            Layout(name="logs", ratio=2)
        )
        return layout

    def _get_header(self) -> Panel:
        return Panel(
            Text(f"🚀 Mission: {self.objective}", justify="center", style="bold cyan"),
            style="white"
        )

    def _get_agents_panel(self) -> Panel:
        table = Table(show_header=True, header_style="bold magenta", expand=True)
        table.add_column("Agent")
        table.add_column("Status")
        
        for agent, status in self.agents_status.items():
            color = "green" if status != "Idle" else "grey50"
            table.add_row(agent, f"[{color}]{status}[/{color}]")
            
        return Panel(table, title="Swarm Entities", border_style="magenta")

    def _get_logs_panel(self) -> Panel:
        log_text = Text.from_markup("\n".join(self.logs))
        return Panel(log_text, title="Mission Logs", border_style="cyan")

    def _get_footer(self) -> Panel:
        elapsed = datetime.now() - self.start_time
        return Panel(
            Text(f"Elapsed: {str(elapsed).split('.')[0]} | ShadowClaw Autonomous Mode", justify="right"),
            style="dim"
        )

    def render(self, live: Live):
        layout = self._make_layout()
        layout["header"].update(self._get_header())
        layout["agents"].update(self._get_agents_panel())
        layout["logs"].update(self._get_logs_panel())
        layout["footer"].update(self._get_footer())
        live.update(layout)
