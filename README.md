# 🐾 ShadowClaw: The Apex Autonomous Operative

![ShadowClaw Status](https://img.shields.io/badge/Status-Operational-success?style=for-the-badge&logo=shadow)
![Tools](https://img.shields.io/badge/Arsenal-206_Active_Tools-red?style=for-the-badge)
![Platform](https://img.shields.io/badge/Platform-Linux_/_Windows-blue?style=for-the-badge)
![AI](https://img.shields.io/badge/Intelligence-RL_Reinforced-blueviolet?style=for-the-badge)

**ShadowClaw** is a state-of-the-art, fully autonomous agent designed for offensive security research, red-team operations, and system self-healing. Unlike standard AI assistants, ShadowClaw is built to **execute**, **learn**, and **repair** itself across distributed infrastructures.

---

## 🔱 206-Tool "Hex-Kali" Arsenal
ShadowClaw synchronizes with enterprise-grade offensive stacks via Model Context Protocol (MCP) and native discovery.
- **HexStrike AI Core**: 150+ specialized cybersecurity tools (ZAP, Nuclei, Gobuster, etc.).
- **Kali Linux Native**: Integration with standard pen-testing binaries.
- **Dynamic Tool Discovery**: Every mission starts with a **System Warmup** that live-synchronizes tools into the agent's brain.

```text
╔══════════════╤═════════════════════════════════════════╗
║ Category     │ Capabilities                            ║
╟──────────────┼─────────────────────────────────────────╢
║ Recon/OSINT  │ Nmap, Amass, Subfinder, Masscan, Zmap   ║
║ Web Exploit  │ Nuclei, Zap, Nikto, Dirbuster, Sqlmap   ║
║ Post-Exploit │ Reverse Shells, Beaconing, C2 Delegation║
║ Self-Healing │ Arsenal Sync, Maintenance, Health Check ║
╚══════════════╧═════════════════════════════════════════╝
```

---

## 🧠 Autonomous Intelligence Core

### 1. Reinforcement Learning (Agent Lightning)
ShadowClaw doesn't just run commands; it learns from every success and failure.
- **Trajectory Logs**: Saves `(State, Action, Reward)` pairs to JSONL files.
- **Adaptive Pivoting**: If a deep scan timeouts, the agent learns to pivot to fast-mode heuristics autonomously.
- **Reward System**: Uses a custom reward function (1.0 for terminal success) to train future-generation models.

### 2. Cross-Platform Self-Healing Engine
The **`SelfHealer`** engine ensures ShadowClaw never "gives up" due to environment errors.
- **Autonomous Repair**: On encountering `Command Not Found`, the agent triggers `./arsenal.sh` or `winget` to install missing dependencies on-the-fly.
- **Proactive Maintenance**: Clears temporary artifacts, removes session locks, and monitors Docker infrastructure health.
- **Platform Agnostic**: Full feature parity between **Arch/BlackArch** and **Windows 11**.

---

## 🛰️ Infrastructure & Memory
- **Dual Vector Context**: Segmented Qdrant collections for `General` vs `Pentest` knowledge to prevent hallucination cross-contamination.
- **Recon Stack**: Distributed pipeline using **Docker, Kafka, and ELK** for real-time traffic analysis and logging.
- **Ollama Red-Team Router**: Automatically detects "Red Team" intents and routes them to uncensored local models, bypassing cloud filters.

---

## 🚀 Deployment

### Unified Launcher (Recommended)
The new launcher manages system warmup, dependency checks, and environment activation in one step.

**Linux / Arch / BlackArch:**
```bash
# 1. Authorize the Arsenal Sync (One-time)
sudo ./arsenal.sh

# 2. Launch the Operative
./shadowclaw.sh
```

**Windows Native:**
```powershell
# Launch via unified powershell script
.\shadowclaw.ps1
```

---

## 🧪 Nexus Simulation
For stress-testing the autonomous core, use the **Nexus Simulation**.
- Spawns multiple independent agent threads in parallel.
- Verifies thread-safety of the SQLite store, RAG pipeline, and MCP bridge.
- Stress-tests concurrency under high-load offensive scenarios.

---

## ⚠️ Disclaimer
**ShadowClaw is strictly for authorized security research and penetration testing.** The developers assume no liability for misuse. Use only on systems where you have explicit, written permission.

**Operational Status**: `Fully Autonomous // Self-Correction Active`
