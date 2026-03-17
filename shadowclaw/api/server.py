"""ShadowClaw API Server — provides end-points for the Interactive Dashboard."""

from fastapi import FastAPI, WebSocket, Request, BackgroundTasks
from fastapi.responses import HTMLResponse
import uvicorn
import json
import asyncio
import logging
from pathlib import Path
from typing import List, Optional

logger = logging.getLogger("shadowclaw.api")

app = FastAPI(title="ShadowClaw Command Center")

# Lazy-initialized globals — created during startup, NOT at import time.
_agent = None
_config = None

# Store active websocket connections
active_connections: List[WebSocket] = []


def _get_agent():
    """Get the lazily-initialized agent."""
    global _agent, _config
    if _agent is None:
        from shadowclaw.config import Config
        from shadowclaw.core.agent import Agent
        _config = Config()
        _agent = Agent(_config, silent=True)
    return _agent


@app.on_event("startup")
async def startup_event():
    """Initialize the agent and start background services on server boot."""
    agent = _get_agent()
    agent.harvester.start()
    logger.info("ShadowClaw Command Center online.")


@app.get("/")
async def get():
    # Serve the built React dashboard
    dist_path = Path(__file__).parent.parent / "ui" / "new_dashboard" / "dist" / "index.html"
    if dist_path.exists():
        with open(dist_path, "r") as f:
            return HTMLResponse(content=f.read())
    
    # Fallback to legacy index.html if build doesn't exist
    legacy_path = Path(__file__).parent.parent / "ui" / "index.html"
    with open(legacy_path, "r") as f:
        return HTMLResponse(content=f.read())

from fastapi.staticfiles import StaticFiles
# Serve static assets (js, css)
assets_path = Path(__file__).parent.parent / "ui" / "new_dashboard" / "dist" / "assets"
if assets_path.exists():
    app.mount("/assets", StaticFiles(directory=str(assets_path)), name="assets")


@app.websocket("/ws/logs")
async def websocket_logs(websocket: WebSocket):
    await websocket.accept()
    active_connections.append(websocket)
    try:
        await websocket.send_text(json.dumps({"type": "log", "message": "Command Center Link Established.", "level": "info"}))
        while True:
            await websocket.receive_text()
    except Exception:
        if websocket in active_connections:
            active_connections.remove(websocket)


class DashboardLogHandler(logging.Handler):
    """Custom logging handler that broadcasts to the dashboard."""
    def emit(self, record):
        log_entry = self.format(record)
        level = "info"
        if record.levelno >= logging.ERROR: level = "err"
        elif record.levelno >= logging.WARNING: level = "warn"

        try:
            loop = asyncio.get_running_loop()
            asyncio.run_coroutine_threadsafe(broadcast_log(log_entry, level), loop)
        except RuntimeError:
            pass  # No running loop — skip broadcast


# Hook into the main logger
dash_handler = DashboardLogHandler()
dash_handler.setFormatter(logging.Formatter('%(message)s'))
logging.getLogger("shadowclaw").addHandler(dash_handler)


async def broadcast_log(message: str, level: str = "info"):
    """Push a log message to all connected dashboard instances."""
    data = json.dumps({"type": "log", "message": message, "level": level})
    for connection in list(active_connections):
        try:
            await connection.send_text(data)
        except Exception:
            if connection in active_connections:
                active_connections.remove(connection)


@app.get("/api/status")
async def get_status():
    agent = _get_agent()
    return {
        "session_id": agent.session_id,
        "provider": "Hybrid (OpenRouter+Ollama)" if agent.use_ollama else "OpenRouter",
        "tools_count": len(agent.tools.tool_names),
        "history_count": len(agent.messages),
        "specialists": agent.specialist_activity,
        "autonomous_pilot": agent.autonomous_pilot
    }


@app.get("/api/simulate/{specialist}")
async def simulate_activity(specialist: str):
    """Trigger mock activity for a specialist to test UI."""
    agent = _get_agent()
    if specialist in agent.specialist_activity:
        tool_map = {
            "recon": "list_directory",
            "exploit": "run_command",
            "phish": "generate_phish_page",
            "stealth": "scrub_evidence"
        }
        agent._update_specialist_status(tool_map[specialist])
        return {"status": "success", "message": f"Simulated activity for {specialist}"}
    return {"status": "error", "message": "Invalid specialist"}


@app.post("/api/delegate")
async def delegate_task(request: Request):
    """Receive and process a task from another ShadowClaw node."""
    agent = _get_agent()
    data = await request.json()
    task_desc = data.get("task")
    if not task_desc:
        return {"status": "error", "message": "No task provided."}

    logger.info(f"Swarm: Received delegated task: {task_desc}")

    try:
        result = agent.process(task_desc)
        return {"status": "success", "result": result}
    except Exception as e:
        logger.error(f"Error processing delegated task: {e}")
        return {"status": "error", "message": str(e)}


@app.post("/api/missions")
async def create_mission(request: Request):
    """Create a new autonomous mission."""
    agent = _get_agent()
    data = await request.json()
    objective = data.get("objective")
    if not objective:
        return {"status": "error", "message": "Objective required."}
    mission = agent.swarm.create_mission(objective)
    return {"status": "success", "mission_id": mission.id}


@app.get("/api/missions/{mission_id}")
async def get_mission_status(mission_id: str):
    """Get the status and logs of a mission."""
    agent = _get_agent()
    summary = agent.swarm.get_status(mission_id)
    return summary


@app.post("/api/missions/{mission_id}/run")
async def run_mission(mission_id: str, background_tasks: BackgroundTasks):
    """Run a mission in the background."""
    agent = _get_agent()
    background_tasks.add_task(agent.swarm.run_mission, mission_id)
    return {"status": "success", "message": f"Mission {mission_id} started in background."}


def start_server(host: str = "0.0.0.0", port: int = 8000):
    """Entry point to start the uvicorn server."""
    uvicorn.run(app, host=host, port=port)


def start_server_background(port: int):
    """Helper for multiprocessing — must be top-level importable."""
    start_server(port=port)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="ShadowClaw API Server")
    parser.add_argument("--host", default="0.0.0.0", help="Host to bind to")
    parser.add_argument("--port", type=int, default=8000, help="Port to listen on")
    args = parser.parse_args()
    start_server(host=args.host, port=args.port)
