param(
    [switch]$DispararAgora,
    [switch]$SemScheduler,
    [switch]$SemWhatsApp,
    [switch]$TestarGroq
)

$ErrorActionPreference = "Stop"

Set-Location (Split-Path -Parent $PSScriptRoot)

if (-not (Test-Path ".\.venv\Scripts\python.exe")) {
    throw "Virtualenv nao encontrado. Rode scripts\setup_windows.ps1 primeiro."
}

& ".\.venv\Scripts\python.exe" preflight.py
if ($LASTEXITCODE -ne 0) {
    throw "Preflight falhou. Corrija os erros antes de iniciar o bot."
}

if ($TestarGroq) {
    & ".\.venv\Scripts\python.exe" scripts\check_groq.py --chat
    if ($LASTEXITCODE -ne 0) {
        throw "Check da Groq falhou. Corrija a chave/modelo antes de iniciar o bot."
    }
}

$runArgs = @("run.py")
if ($DispararAgora) {
    $runArgs += "--disparar-agora"
}
if ($SemScheduler) {
    $runArgs += "--sem-scheduler"
}
if ($SemWhatsApp) {
    $runArgs += "--sem-whatsapp"
}

& ".\.venv\Scripts\python.exe" @runArgs
