# 🐾 ShadowClaw Agent

![ShadowClaw Logo](https://img.shields.io/badge/Status-Active-success) ![Python](https://img.shields.io/badge/Python-3.10%2B-blue) ![License](https://img.shields.io/badge/License-MIT-green)

**ShadowClaw** is a fully autonomous, multi-agent cybersecurity and system administration framework. Built from the ground up for offensive security research and advanced automation, it operates directly on the host OS with advanced memory retrieval, self-correcting logic, and censorship-bypassing LLM routing.

---

## 🔥 Key Features

### 1. Hybrid LLM Routing Engine (Censorship Bypass)
Standard LLMs (like Claude, GPT-4, or OpenRouter models) are notoriously difficult to use for penetration testing or exploit development because they trip alignment/safety filters.
ShadowClaw uses a custom `OllamaRouter` to keyword-classify requests:
- **General Tasks:** Routes to fast, capable cloud models (via OpenRouter).
- **Red-Team Tasks:** Automatically diverts sensitive payloads (exploits, reverse shells, etc.) to a specialized, uncensored local model (e.g., `qwen3.5-uncensored` or `f0rc3ps/nu11secur1tyAIRedTeam`) running on Ollama.

### 2. Specialized Multi-Agent Swarm (`pyautogen`)
When ShadowClaw encounters a complex, recursive coding challenge, it delegates the task to its internal AutoGen swarm. This isn't just a generic coder anymore; it's a team of specialists:
- **ShadowClaw_Recon:** Focuses on service discovery and port scanning.
- **ShadowClaw_Exploit:** Focuses on payload crafting and vulnerability research.
- **ShadowClaw_Phish:** Focuses on social engineering and psychological pretexts.
These agents collaborate in a `GroupChat` orchestrated by a `GroupChatManager` to solve multi-stage objectives.

### 3. Advanced Web Scraping & Bot Evasion
Most AI agents use basic HTTP requests (`requests` or `BeautifulSoup`) to read the web, which get instantly blocked by Cloudflare, DataDome, and WAFs.
ShadowClaw integrates **Scrapling** and **Playwright** to spin up headless Chromium instances with stealth fingerprints. It can bypass enterprise-grade bot protection (like Sannysoft) to scrape, parse into Markdown, and ingest target data into vector memory.

### 5. Recursive Memory & Reflections
ShadowClaw now learns from its own history. Using the **Reflection Agent**, it reviews past session logs to distill tactical lessons (e.g., "Always use -sT scan for this domain"). These lessons are stored in a dedicated Qdrant collection and automatically injected into the system prompt for future tasks.

### 5. Recon Stack & Dual Memory Systems
ShadowClaw now ships with a full OS Reconnaissance backend via Docker Compose.
- **ELK & Kafka**: Distributed data pipelining. Scans from `masscan`, `zmap`, and `whatweb` are piped instantly to Kibana.
- **Dual Vector Space**: Qdrant memory is dynamically segregated into `shadowclaw_general` and `shadowclaw_pentest`. The agent can pull hacking techniques specifically without clashing with standard RAG data.
- **Dataset Ingestion**: You can provide `.json`, `.csv`, or `.txt` datasets (code, exploits, documentation) and the AI can ingest them dynamically into its custom memory banks using `/ingest`.

### 6. Multimodal Vision ("Eyes")
The inclusion of the `analyze_screen` tool allows the agent to take system screenshots and analyze them using local vision models (like Llama-3-Vision). It can now "see" browser results or desktop states directly.

### 7. Stealth & Anti-Forensics
Operational security is prioritized via:
- `scrub_evidence`: Wipes bash history and temporary artifacts.
- `obfuscate_python_code`: Wraps investigative payloads in evasion layers.

### 8. Reinforcement Learning Telemetry
Through **Agent Lightning**, ShadowClaw logs `(State, Action, Reward)` pairs. We provide an `RLDatasetBuilder` in `core/train_loop.py` to convert these trajectories into SFT datasets for local model fine-tuning.

---

## 🛠️ Installation

### Linux / WSL (Recommended)
ShadowClaw was built natively for Linux. For Debian/Arch based systems, simply run the setup script to bootstrap the Python venv, dependencies, Qdrant, and Ollama.

```bash
git clone https://github.com/slizzy020k-prog/shadowclaw.git
cd shadowclaw

# Boot up the databases, ELK stack, Kafka, and Recon Node:
docker-compose up -d --build

# Set up the Python environment:
chmod +x install.sh
./install.sh
```

### Windows (Native)
We provide a PowerShell installation script to bootstrap the virtual environment and install Playwright natively on Windows.

> **Note:** To run ShadowClaw natively on Windows, you must separately install:
> 1. [Ollama natively for Windows](https://ollama.com/download/windows)
> 2. [Docker Desktop](https://www.docker.com/products/docker-desktop/) (Used to run the Qdrant DB, ELK stack, Kafka, and the `shadowclaw-recon-node`).
> 
> To launch the full memory and recon stack via Docker:
> ```powershell
> docker-compose up -d --build
> ```

Run the bootstrapper as an Administrator (if you encounter execution policy errors, bypass them as shown below):
```powershell
git clone https://github.com/slizzy020k-prog/shadowclaw.git
cd shadowclaw
Set-ExecutionPolicy Bypass -Scope Process -Force
.\install.ps1
```

---

## 🚀 Usage

ShadowClaw now features a **Unified Command Center**. Running the main module starts the background API server (for the dashboard) and the primary interactive CLI simultaneously.

```bash
# Start the full ecosystem (CLI + Background Dashboard)
python -m shadowclaw
```

### Advanced Startup Options
- **CLI Only**: `python -m shadowclaw --cli`
- **Server Only**: `python -m shadowclaw --server --port 8080`
- **Custom Harbor**: By default, the API server binds to `http://localhost:8080`.

Ask it to perform a task:
* *"Scrape https://bot.sannysoft.com using the scrapling engine and extract the headers."*
* *"Write a reverse shell using the internal autogen swarm."*
* *"Search your memory for the SSH credentials we found yesterday."*

---

## ⚠️ Disclaimer
**ShadowClaw is built strictly for authorized security research, penetration testing, and system administration.** The developers assume no liability and are not responsible for any misuse, damage, or illegal activities caused by this software. Do not use ShadowClaw against any network or system without explicit, written permission from the owner.
