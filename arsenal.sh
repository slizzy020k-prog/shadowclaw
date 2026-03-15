#!/bin/bash

# ═══════════════════════════════════════════════════════════
# ShadowClaw Arsenal Sync
# 🏴 Arch/BlackArch Offensive Tool Deployer
# ═══════════════════════════════════════════════════════════

echo "🏴 Initializing Arsenal Sync for ShadowClaw..."

# Check if user is on Arch/BlackArch
if [ ! -f /etc/arch-release ]; then
    echo "❌ Error: This script is optimized for Arch Linux / BlackArch."
    exit 1
fi

# List of essential offensive tools for HexStrike AI
TOOLS=(
    "aircrack-ng"
    "amass"
    "owasp-zap"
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

# Check for non-interactive flag
AUTO_YES=false
if [[ "$1" == "-y" || "$1" == "--yes" ]]; then
    AUTO_YES=true
fi

echo "🛰️  Checking for missing tools..."
MISSING_TOOLS=()
for tool in "${TOOLS[@]}"; do
    if ! command -v "$tool" &> /dev/null && ! pacman -Qs "$tool" &> /dev/null; then
        MISSING_TOOLS+=("$tool")
    fi
done

if [ ${#MISSING_TOOLS[@]} -eq 0 ]; then
    echo "✅ Your arsenal is 100% complete. ShadowClaw is fully armed."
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
