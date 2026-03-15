#!/bin/bash

# ═══════════════════════════════════════════════════════════
# ShadowClaw Arsenal Sync
# 🏴 Arch/BlackArch Offensive Tool Deployer
# ═══════════════════════════════════════════════════════════

echo "🏴 Initializing Arsenal Sync for ShadowClaw..."

# Ensure local go/bin is in PATH for the check
export PATH="$HOME/go/bin:$PATH"

# Check if user is on Arch/BlackArch
if [ ! -f /etc/arch-release ]; then
    echo "❌ Error: This script is optimized for Arch Linux / BlackArch."
    exit 1
fi

# List of essential offensive tools for HexStrike AI
TOOLS=(
    "aircrack-ng"
    "amass"
    "zaproxy"
    "nuclei"
    "gobuster"
    "httpx"
    "subfinder"
    "naabu"
    "masscan"
    "zmap"
    "nmap"
    "nikto"
    "wireshark-cli"
    "metasploit"
    "sqlmap"
    "ffuf"
)

# Check for flags
AUTO_YES=false
CHECK_ONLY=false
TARGET_TOOLS=()

for arg in "$@"; do
    case $arg in
        -y|--yes)
            AUTO_YES=true
            ;;
        --check)
            CHECK_ONLY=true
            ;;
        *)
            TARGET_TOOLS+=("$arg")
            ;;
    esac
done

# Use specific tools if provided, otherwise use the full arsenal
IF_TOOLS_PROVIDED=false
if [ ${#TARGET_TOOLS[@]} -gt 0 ]; then
    ACTIVE_TOOLS=("${TARGET_TOOLS[@]}")
    IF_TOOLS_PROVIDED=true
else
    ACTIVE_TOOLS=("${TOOLS[@]}")
fi

echo "🛰️  Checking for missing tools..."
MISSING_TOOLS=()
for tool in "${ACTIVE_TOOLS[@]}"; do
    if ! command -v "$tool" &> /dev/null && ! pacman -Qs "$tool" &> /dev/null; then
        MISSING_TOOLS+=("$tool")
    fi
done

if [ ${#MISSING_TOOLS[@]} -eq 0 ]; then
    if [ "$IF_TOOLS_PROVIDED" = true ]; then
        echo "✅ Tool(s) already present: ${ACTIVE_TOOLS[*]}"
    else
        echo "✅ Your arsenal is 100% complete. ShadowClaw is fully armed."
    fi
    exit 0
fi

if [ "$CHECK_ONLY" = true ]; then
    echo "📦 Missing components: ${MISSING_TOOLS[*]}"
    exit 0
fi

echo "📦 Missing components detected: ${MISSING_TOOLS[*]}"

if [ "$AUTO_YES" = true ]; then
    echo "🚀 Auto-syncing arsenal (non-interactive)..."
    if sudo pacman -S --needed --noconfirm "${MISSING_TOOLS[@]}"; then
        echo "✅ Arsenal synchronization complete."
        exit 0
    else
        echo "❌ Error: Failed to sync arsenal. Please check sudo permissions."
        exit 1
    fi
fi

echo "⚠️  This action requires sudo privileges to sync with BlackArch repositories."
echo "   Command: sudo pacman -S --needed ${MISSING_TOOLS[*]}"

read -p "🚀 Sync arsenal now? (y/n) " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    if sudo pacman -S --needed "${MISSING_TOOLS[@]}"; then
        echo "✅ Arsenal synchronization complete."
    else
        echo "❌ Error: Arsenal sync failed."
    fi
else
    echo "⏭️  Sync skipped. Some HexStrike tools may fail until these are installed."
fi
