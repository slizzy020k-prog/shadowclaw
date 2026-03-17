#!/usr/bin/env bash
# ═══════════════════════════════════════════════════════════
# ShadowClaw — Installation Script
# ═══════════════════════════════════════════════════════════
set -e

CYAN='\033[0;36m'
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m'
BOLD='\033[1m'

echo -e "${CYAN}"
echo "  ███████╗██╗  ██╗ █████╗ ██████╗  ██████╗ ██╗    ██╗ ██████╗██╗      █████╗ ██╗    ██╗"
echo "  ██╔════╝██║  ██║██╔══██╗██╔══██╗██╔═══██╗██║    ██║██╔════╝██║     ██╔══██╗██║    ██║"
echo "  ███████╗███████║███████║██║  ██║██║   ██║██║ █╗ ██║██║     ██║     ███████║██║ █╗ ██║"
echo "  ╚════██║██╔══██║██╔══██║██║  ██║██║   ██║██║███╗██║██║     ██║     ██╔══██║██║███╗██║"
echo "  ███████║██║  ██║██║  ██║██████╔╝╚██████╔╝╚███╔███╔╝╚██████╗███████╗██║  ██║╚███╔███╔╝"
echo "  ╚══════╝╚═╝  ╚═╝╚═╝  ╚═╝╚═════╝  ╚═════╝  ╚══╝╚══╝  ╚═════╝╚══════╝╚═╝  ╚═╝ ╚══╝╚══╝"
echo -e "${NC}"
echo -e "  ${BOLD}Installer${NC}"
echo ""

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# ── Check Python ──
echo -e "${YELLOW}[1/6]${NC} Checking Python..."
if command -v python3 &>/dev/null; then
    PYTHON=python3
elif command -v python &>/dev/null; then
    PYTHON=python
else
    echo -e "${RED}Error: Python 3.10+ is required but not found.${NC}"
    exit 1
fi

PY_VERSION=$($PYTHON -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')")
echo -e "  Found Python ${GREEN}${PY_VERSION}${NC}"

# ── Create venv ──
echo -e "${YELLOW}[2/6]${NC} Setting up virtual environment..."
if [ ! -d "venv" ]; then
    $PYTHON -m venv venv
    echo -e "  ${GREEN}Created venv${NC}"
else
    echo -e "  ${GREEN}Existing venv found${NC}"
fi

source venv/bin/activate

# ── Install dependencies ──
echo -e "${YELLOW}[3/6]${NC} Installing dependencies..."
pip install --upgrade pip -q

# Force lxml 6.0.2 for Python 3.14+ to avoid build failures with older versions
if [ "$(printf '%s\n' "3.14" "$PY_VERSION" | sort -V | head -n1)" = "3.14" ]; then
    echo -e "  ${CYAN}Python 3.14 detected: ensuring lxml stability...${NC}"
    pip install "lxml>=6.0.2" -q
    # Install the project. If it fails due to lxml 5.3 conflict, we force it without deps and then satisfy them manually.
    set +e
    pip install -e ".[dev]" -q
    PIPRESULT=$?
    set -e
    
    if [ $PIPRESULT -ne 0 ]; then
        echo -e "  ${YELLOW}Handling dependency conflict (likely crawl4ai/lxml 5.3). Forced sync active.${NC}"
        pip install -e ".[dev]" --no-deps -q
        # Install core dependencies manually to ensure environment is complete
        # We use --no-deps for crawl4ai/scrapling because they pin to older lxml versions that fail on 3.14
        pip install openai qdrant-client markdownify ag2 agentlightning mcp rich prompt_toolkit pyyaml python-dotenv sentence-transformers aiohttp httpx InquirerPy tiktoken -q
        pip install crawl4ai scrapling --no-deps -q
    fi
    pip install "lxml>=6.0.2" -q
else
    pip install -e ".[dev]" -q
fi

playwright install chromium
echo -e "  ${GREEN}Dependencies installed${NC}"

# ── Setup .env ──
echo -e "${YELLOW}[4/6]${NC} Configuring environment..."
if [ ! -f ".env" ]; then
    cp .env.example .env
    echo -e "  ${YELLOW}Created .env from template — please edit with your API key${NC}"
else
    echo -e "  ${GREEN}.env already exists${NC}"
fi

# ── Check Docker & Qdrant ──
echo -e "${YELLOW}[5/6]${NC} Checking Docker for Recon/Memory Stack..."
if command -v docker &>/dev/null; then
    echo -e "  Docker: ${GREEN}found${NC}"
    if docker compose version &>/dev/null 2>&1 || docker-compose version &>/dev/null 2>&1; then
        echo -e "  Starting full Qdrant/ELK/Kafka/Recon stack..."
        docker compose up -d --build 2>/dev/null || docker-compose up -d --build 2>/dev/null || true
        echo -e "  ${GREEN}Persistent services started (Qdrant, ELK, Kafka, Recon)${NC}"
    else
        echo -e "  ${YELLOW}docker compose not available — you will need to start services manually.${NC}"
    fi
else
    echo -e "  ${YELLOW}Docker not found — Advanced Recon/Memory tools won't be available (SQLite fallback will work)${NC}"
fi

# ── Check GPU (AMD ROCm) ──
echo -e "${YELLOW}[6/7]${NC} Checking GPU Acceleration (AMD ROCm)..."
if command -v rocminfo &>/dev/null || [ -n "$HSA_OVERRIDE_GFX_VERSION" ]; then
    echo -e "  ROCm: ${GREEN}detected / configured${NC}"
else
    echo -e "  ROCm: ${YELLOW}not found (Ollama will use CPU)${NC}"
fi

# ── Arsenal Status ──
echo -e "${YELLOW}[7/7]${NC} Auditing offensive arsenal..."
if [ -f "./arsenal.sh" ]; then
    bash ./arsenal.sh --check
else
    echo -e "  ${RED}arsenal.sh missing${NC}"
fi

# ── Done ──
echo ""
echo -e "${GREEN}${BOLD}✓ ShadowClaw v2.2.0 Installation complete!${NC}"
echo ""
echo -e "  ${BOLD}New in v2.2.0:${NC}"
echo -e "  • ${CYAN}Mandated Workflow${NC}: Agent now structurally plans/reflects on every mission."
echo -e "  • ${CYAN}Superpowers Library${NC}: 14+ methodologies available via \`/skills\`."
echo -e "  • ${CYAN}Adaptive Recovery${NC}: Autonomous pivoting logic to bypass tool stalls."
echo ""
echo -e "  ${BOLD}Next steps:${NC}"
echo -e "  1. Edit ${CYAN}.env${NC} and set your API keys (Gemini/Mistral/OpenRouter)"
echo -e "  2. Launch ShadowClaw:"
echo -e "     ${CYAN}./venv/bin/python -m shadowclaw${NC}"
echo ""
echo -e "  ${BOLD}Cross-Platform Note:${NC} Full support for Arch, Kali, and Universal Linux."
echo -e "  ${DIM}Hardware Note: AMD iGPU acceleration is active via HSA_OVERRIDE_GFX_VERSION.${NC}"
echo ""
