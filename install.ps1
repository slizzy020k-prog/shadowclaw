# Requires -RunAsAdministrator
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
Write-Host "[*] Checking Pip installation..." -ForegroundColor Yellow
$PipPath = Get-Command pip -ErrorAction SilentlyContinue
if (-not $PipPath) {
    Write-Host "[!] Pip is not installed or not in PATH." -ForegroundColor Red
    exit 1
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

& $PipExec install -r requirements.txt | Out-Null
if ($LASTEXITCODE -ne 0) {
    # Fallback to direct library installation if requirements.txt gives issues
    Write-Host "[!] Failing to load requirements.txt. Installing bare dependencies..." -ForegroundColor Yellow
    & $PipExec install qdrant-client sentence-transformers openai requests pyyaml python-dotenv prompt_toolkit rich scrapling[playwright] markdownify pyautogen agentlightning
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
Write-Host "    Installation Complete!                " -ForegroundColor Cyan
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "NOTE: To run ShadowClaw natively, you need two more background services:" -ForegroundColor Yellow
Write-Host "  1. Ollama (for local red-team models): Download from https://ollama.com/download/windows"
Write-Host "  2. Qdrant (for Vector Memory): Use Docker Desktop -> 'docker run -p 6333:6333 qdrant/qdrant'"
Write-Host ""
Write-Host "To start the agent run:" -ForegroundColor Green
Write-Host "  .\venv\Scripts\python.exe -m shadowclaw" -ForegroundColor Green
Write-Host ""
