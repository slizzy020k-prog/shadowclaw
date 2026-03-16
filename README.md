# 🐾 ShadowClaw: The Apex Autonomous Operative

![ShadowClaw Status](https://img.shields.io/badge/Status-Operational-success?style=for-the-badge&logo=shadow)
![Tools](https://img.shields.io/badge/Arsenal-206_Active_Tools-red?style=for-the-badge)
![API](https://img.shields.io/badge/API-Hybrid_Native-orange?style=for-the-badge)
![AI](https://img.shields.io/badge/Intelligence-RL_Reinforced-blueviolet?style=for-the-badge)

**ShadowClaw** is a state-of-the-art, fully autonomous agent designed for offensive security research, red-team operations, and system self-healing. Unlike standard AI assistants, ShadowClaw is built to **execute**, **learn**, and **repair** itself across distributed infrastructures.

---

## 🔱 The 206-Tool "Hex-Kali" Arsenal

ShadowClaw integrates a dual-layer offensive stack, combining high-speed native capabilities with the full power of the Kali Linux toolset via MCP.

### 1. Native Autonomous Tools (42)
These tools are built directly into the ShadowClaw core for maximum speed and zero-latency execution.

| Category | Tools |
| :--- | :--- |
| **Recon & Enumeration** | `port_scan`, `run_masscan`, `run_zmap`, `enumerate_services`, `crtsh_search`, `hackertarget_search`, `metadata_analyzer`, `run_whatweb` |
| **Orchestration & Workflow** | `start_autonomous_mission`, `delegate_to_autogen` (Swarm), `consult_skill`, `list_skills`, `delegate_remote_task` |
| **Exploitation & Red-Team** | `manage_listener`, `generate_beacon`, `generate_phish_page`, `send_phish_campaign`, `obfuscate_python_code` |
| **System & Survival** | `scrub_evidence`, `sync_arsenal_tools`, `check_node_status`, `mask_environment`, `hide_process`, `run_maintenance_task` |
| **File & Data Ops** | `read_file`, `write_file`, `edit_file`, `find_files`, `search_files`, `list_directory`, `run_command` |
| **Memory & Intelligence** | `search_memory`, `recall_session`, `search_scraped_data`, `ingest_dataset`, `scrape_url`, `ask_local_specialist` |
| **Interface & Vision** | `analyze_screen` (Computer Vision), `mcp_list_tools`, `mcp_call_tool` |

### 2. Kali Linux & Pentest MCP Stack (150+)
Direct access to the standard offensive suite via the **Pentest MCP** bridge.
- **Vulnerability Scanning**: `nuclei`, `nikto`, `zap-cli`, `openvas`
- **Web Assessment**: `gobuster`, `dirb`, `ffuf`, `arjun`, `sqlmap`
- **Wireless & Network**: `bettercap`, `responder`, `snmp-check`
- **Password & Cryptography**: `john`, `hashcat`, `medusa`, `hydra`
- **Asset Discovery**: `amass`, `subfinder`, `assetfinder`

---

## 🏗️ Core Development Methodologies (Superpowers)
ShadowClaw uses a library of 14+ specialized agentic workflows (Superpowers) located in `_agent/skills/`. Use the `/skills` command in the CLI to list them.

| Methodology | Description |
| :--- | :--- |
| **test-driven-development** | Implement any feature or bugfix by writing tests first. |
| **systematic-debugging** | Structured approach to root-cause analysis and fixing unexpected behavior. |
| **writing-plans** | Comprehensive technical planning for multi-step tasks. |
| **executing-plans** | Logic for executing complex implementation plans with review checkpoints. |
| **subagent-driven-development** | Spawning parallel subagents to handle independent implementation tasks. |
| **requesting-code-review** | Verifying major features meet requirements before completion. |
| **receiving-code-review** | Rigorous processing and verification of reviewer feedback. |
| **brainstorming** | Creative exploration of user intent and design before implementation. |
| **dispatching-parallel-agents** | Handling 2+ independent tasks simultaneously without state conflict. |
| **finishing-a-development-branch** | Structured options for merging, PR creation, or branch cleanup. |
| **using-git-worktrees** | Isolated feature development using Git worktrees for safety. |
| **using-superpowers** | Initial conversation protocol for identifying the best methodology. |
| **verification-before-completion** | Running final verification commands before claiming success. |
| **writing-skills** | Creating or refining new agentic methodologies. |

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
