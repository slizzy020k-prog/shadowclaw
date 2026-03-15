#!/bin/bash

# ═══════════════════════════════════════════════════════════
# ShadowClaw Performance Boost
# 🚀 AMD iGPU Acceleration (Radeon 680M/700M)
# ═══════════════════════════════════════════════════════════

echo "🚀 Initializing AI Performance Boost for AMD Hardware..."

# 1. Install ROCm HIP Runtime via yay
if command -v yay &> /dev/null; then
    echo "📦 Installing ROCm HIP Runtime (HIP/ROCm acceleration)..."
    yay -S --needed --noconfirm rocm-hip-runtime rocm-opencl-runtime
else
    echo "❌ Error: yay not found. Please install rocm-hip-runtime and rocm-opencl-runtime manually."
    exit 1
fi

# 2. Configure HSA Override for Rembrandt (Radeon 680M)
# This forces the RDNA2 iGPU to use a compatible GFX version that Ollama recognizes.
GFX_VERSION="10.3.0"
echo "🛠️  Configuring HSA Override for GFX $GFX_VERSION..."

# Inject into environment if not already there
if ! grep -q "HSA_OVERRIDE_GFX_VERSION" ~/.bashrc; then
    echo "export HSA_OVERRIDE_GFX_VERSION=$GFX_VERSION" >> ~/.bashrc
    echo "✅ HSA_OVERRIDE_GFX_VERSION added to .bashrc"
else
    echo "⏭️  HSA_OVERRIDE_GFX_VERSION already configured."
fi

# 3. Apply to Ollama Systemd Service (if exists)
SERVICE_FILE="/etc/systemd/system/ollama.service"
if [ -f "$SERVICE_FILE" ]; then
    echo "⚙️  Updating Ollama systemd service for hardware acceleration..."
    echo "⚠️  This step requires sudo privileges."
    
    # Check if Environment entry exists
    if ! sudo grep -q "HSA_OVERRIDE_GFX_VERSION" "$SERVICE_FILE"; then
        sudo sed -i "/\[Service\]/a Environment=HSA_OVERRIDE_GFX_VERSION=$GFX_VERSION" "$SERVICE_FILE"
        sudo systemctl daemon-reload
        sudo systemctl restart ollama
        echo "✅ Ollama service restarted with hardware acceleration enabled."
    else
        echo "⏭️  Ollama service already configured."
    fi
else
    echo "🔍 Ollama service not found at $SERVICE_FILE. Skipping systemd config."
    echo "💡 Run Ollama with: HSA_OVERRIDE_GFX_VERSION=$GFX_VERSION ollama serve"
fi

# 4. Pull the optimized vision model
echo "📦 Pulling lightweight vision model (moondream)..."
ollama pull moondream

echo "🏁 Optimization complete. Please REBOOT or RELOGIN for changes to take full effect."
echo "🚀 After reboot, your Radeon 680M will handle the AI heavy lifting!"
