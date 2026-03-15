#!/bin/bash

# ═══════════════════════════════════════════════════════════
# ShadowClaw Unified Launcher
# 🚀 Automated Warmup & Agent Execution
# ═══════════════════════════════════════════════════════════

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV_PATH="$SCRIPT_DIR/venv"
PYTHON_BIN="$VENV_PATH/bin/python3"

# Check for virtual environment
if [ ! -d "$VENV_PATH" ]; then
    echo "❌ Error: Virtual environment not found at $VENV_PATH"
    echo "   Run ./install.sh first."
    exit 1
fi

# Set project root in PYTHONPATH
export PYTHONPATH="$SCRIPT_DIR:$PYTHONPATH"

# Run the agent (system warmup logic is embedded in Agent.__init__)
echo "Initializing ShadowClaw offensive core..."
exec "$PYTHON_BIN" -m shadowclaw "$@"
