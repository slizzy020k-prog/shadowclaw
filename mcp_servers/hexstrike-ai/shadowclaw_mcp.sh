#!/bin/bash
# Environment configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV_PYTHON="/home/arch/Project/venv/bin/python3"
SERVER_SCRIPT="$SCRIPT_DIR/hexstrike_server.py"
MCP_SCRIPT="$SCRIPT_DIR/hexstrike_mcp.py"

export HEXSTRIKE_FORCE_AUTOMATION=1

# Check if hexstrike server is already running on port 8888
if ! lsof -i:8888 > /dev/null 2>&1; then
    echo "Starting HexStrike AI Server..." >&2
    nohup "$VENV_PYTHON" "$SERVER_SCRIPT" > "$SCRIPT_DIR/server.log" 2>&1 &
    # Give it a few seconds to start
    sleep 5
fi

# Run the MCP client (this will communicate via stdio)
exec "$VENV_PYTHON" "$MCP_SCRIPT" --server http://127.0.0.1:8888
