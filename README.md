# 🐾 ShadowClaw: The Apex Autonomous Operative

![ShadowClaw Status](https://img.shields.io/badge/Status-Operational-success?style=for-the-badge&logo=shadow)
![Tools](https://img.shields.io/badge/Arsenal-206_Active_Tools-red?style=for-the-badge)
![API](https://img.shields.io/badge/API-Hybrid_Native-orange?style=for-the-badge)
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

### 1. Hybrid Multi-Provider Routing
ShadowClaw now features a high-performance routing layer that bypasses traditional proxies for maximum reliability and lower latency.
- **Direct Native Integration**: Automatically detects and routes to **Mistral AI** and **Google Gemini** native APIs when keys are detected in `.env`.
- **Intelligent Translation**: Seamlessly translates OpenRouter-style model strings (e.g., `google/gemini-2.0-flash-001`) into native provider formats on-the-fly.
- **Reliability Layer**: Built-in `120s` timeout and `3x` retry logic specifically tuned for offensive payloads.

### 2. Mandated Mission Lifecycle (v2.2.0)
ShadowClaw structurally follows a strict 4-stage engine for every objective:
- **PLAN**: Mandatory autonomous planning phase using the **Superpowers** skill library (`_agent/skills/`). Generates a `TACTICAL_PLAN` before action.
- **EXECUTE**: Orchestrates complex tasks via the **Swarm** (`delegate_to_autogen`). Solo execution is reserved for atomic tasks.
- **REPORT**: Provides technical summaries of all successes, failures, and mission outputs.
- **LEARN**: Automatically triggers the `ReflectionAgent` post-task to distill lessons into long-term vector memory.

### 3. Adaptive Strategy Recovery (Pivoting)
The **Adaptive Pivot** engine ensure ShadowClaw never "gives up" due to persistent failures or logic loops.
- **Autonomous Pivoting**: If a strategy stalls or fails 3 times, the agent is structurally force-instructed to pivot to alternative tools, parameters, or heuristics.
- **Resilient Orchestration**: Loops are detected and broken via dynamic system-level interventions, forcing the agent to find creative paths around obstacles.

### 4. Reinforcement Learning (Agent Lightning)
ShadowClaw doesn't just run commands; it learns from every success and failure.
- **Trajectory Logs**: Saves `(State, Action, Reward)` pairs to JSONL files for offline fine-tuning.
- **Reward System**: Uses a custom reward function (1.0 for terminal success) to train future-generation models.

### 5. Cross-Platform Self-Healing Engine
The **`SelfHealer`** engine ensures environmental continuity.
- **Autonomous Repair**: On encountering `Command Not Found`, the agent triggers `./arsenal.sh` or `winget` to install missing dependencies on-the-fly.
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

---

## 🛠️ Technical Deep Dive: Hybrid Routing Architecture

ShadowClaw's orchestration layer (specifically within `shadowclaw/llm/openrouter.py`) implements a unique **Hybrid Routing** strategy:

1.  **Direct Execution Path**: If a model request starts with `mistralai/` or `google/`, the agent checks for a native API key. If found, it establishes a direct persistent connection to the provider's production endpoint (e.g., `api.mistral.ai`).
2.  **Adaptive Translation**: The routing core strips "OpenRouter-ism" (like `:free` suffixes) and maps IDs to native formats (e.g., `google/gemini-2.0-flash-001` → `gemini-2.0-flash-001`).
3.  **Low-Latency Stream Handling**: By bypassing proxies, ShadowClaw achieves raw-provider latency, crucial for real-time interactive "Talking" tasks and high-speed tool output processing.
4.  **Resilience Protocol**: Each native client is configured with custom timeout envelopes and auto-retry backoffs, ensuring that one failing provider doesn't stall the entire mission.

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
