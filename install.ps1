# Requires -RunAsAdministrator
# Note: If you get an execution policy error, consider running this first:
# Set-ExecutionPolicy Bypass -Scope Process -Force
<#
.SYNOPSIS
    Automated installation script for ShadowClaw Agent on Windows via PowerShell.
.DESCRIPTION
    Installs Python dependencies, sets up a virtual environment, and provides 
    instructions for the external dependencies (Qdrant, Ollama, Playwright).
#>

Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "   ShadowClaw Agent - Windows Setup       " -ForegroundColor Cyan
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host ""

# 1. Check Python installation
Write-Host "[*] Checking Python installation..." -ForegroundColor Yellow
$PythonPath = Get-Command python -ErrorAction SilentlyContinue
if (-not $PythonPath) {
    Write-Host "[!] Python is not installed or not in PATH." -ForegroundColor Red
    Write-Host "Please download Python 3.10+ from https://www.python.org/downloads/windows/" -ForegroundColor Red
    exit 1
}

$PythonVersion = python --version
Write-Host "[+] Found Python: $PythonVersion" -ForegroundColor Green

# 2. Check Pip installation
Write-Host "[5/5] Checking Docker for Recon/Memory Stack..." -ForegroundColor Yellow
if (Get-Command docker-compose -ErrorAction SilentlyContinue) {
    Write-Host "  Starting full Qdrant/ELK/Kafka/Recon stack..." -ForegroundColor Green
    docker-compose up -d --build 2>$null
    Write-Host "  Persistent services started (Qdrant, ELK, Kafka, Recon)" -ForegroundColor Green
} elseif (Get-Command docker -ErrorAction SilentlyContinue) {
    if (docker compose version 2>$null) {
        Write-Host "  Starting full Qdrant/ELK/Kafka/Recon stack..." -ForegroundColor Green
        docker compose up -d --build 2>$null
        Write-Host "  Persistent services started (Qdrant, ELK, Kafka, Recon)" -ForegroundColor Green
    } else {
        Write-Host "  Docker found but docker-compose missing. Start services manually." -ForegroundColor Yellow
    }
} else {
    Write-Host "  Docker not found. Advanced Recon/Memory tools won't be available (SQLite will be used)." -ForegroundColor Yellow
}

# 3. Create Virtual Environment
Write-Host "[*] Setting up virtual environment (venv)..." -ForegroundColor Yellow
if (-not (Test-Path -Path "venv")) {
    python -m venv venv
    Write-Host "[+] Virtual environment created." -ForegroundColor Green
} else {
    Write-Host "[*] Virtual environment already exists." -ForegroundColor Gray
}

# 4. Activate Venv and Install Dependencies
Write-Host "[*] Installing Python dependencies..." -ForegroundColor Yellow
$PipExec = ".\venv\Scripts\pip.exe"

& $PipExec install --upgrade pip -q

# Handle Python 3.14+ lxml build issues
if ($PythonVersion -match "3\.14") {
    Write-Host "  [!] Python 3.14 detected: forcing binary lxml>=6.0.2 to avoid build failure" -ForegroundColor Cyan
    & $PipExec install lxml>=6.0.2 --only-binary lxml -q
}

& $PipExec install -e ".[dev]" -q
if ($LASTEXITCODE -ne 0) {
    Write-Host "[!] Failed to install dependencies from pyproject.toml." -ForegroundColor Red
    exit 1
}

Write-Host "[+] Dependencies installed successfully." -ForegroundColor Green

# 5. Bootstrap Playwright Browsers (For Scrapling)
Write-Host "[*] Bootstrapping Headless Browsers for Anti-Bot Bypassing..." -ForegroundColor Yellow
$PlaywrightExec = ".\venv\Scripts\playwright.exe"
& $PlaywrightExec install chromium

# 6. Copy Configs
if (-not (Test-Path -Path ".env")) {
    if (Test-Path -Path ".env.example") {
        Copy-Item -Path ".env.example" -Destination ".env"
        Write-Host "[+] Created .env file from template. Please add your OPENROUTER_API_KEY inside." -ForegroundColor Green
    }
}

Write-Host ""
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "    ShadowClaw v2.2.0 Setup Complete!     " -ForegroundColor Cyan
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "[+] New in v2.2.0:" -ForegroundColor White
Write-Host "  • Mandated Workflow: Planning & Reflection phases active." -ForegroundColor Green
Write-Host "  • Superpowers Library: 14+ methodologies accessible via /skills." -ForegroundColor Green
Write-Host "  • Adaptive Recovery: Autonomous pivoting for tool stalls." -ForegroundColor Green
Write-Host ""
Write-Host "[+] Token Counter: tiktoken enabled (Precise context management active)" -ForegroundColor Green
Write-Host "[+] Hybrid Routing: Shared Cloud/Local specialist tools configured" -ForegroundColor Green
Write-Host ""
Write-Host "NOTE: To run ShadowClaw natively, you need background services:" -ForegroundColor Yellow
Write-Host "  1. Ollama (local models): Download from https://ollama.com/download/windows"
Write-Host "  2. Qdrant (Vector Memory): Use Docker Desktop -> 'docker run -p 6333:6333 qdrant/qdrant'"
Write-Host ""
Write-Host "Cross-Platform Note: Native support for Windows 10/11, Arch, and Kali." -ForegroundColor White
Write-Host ""
Write-Host "To start the agent run:" -ForegroundColor Green
Write-Host "  .\venv\Scripts\python.exe -m shadowclaw" -ForegroundColor Green
Write-Host ""
