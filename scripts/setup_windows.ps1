param(
    [switch]$TestarGroq
)

$ErrorActionPreference = "Stop"

Set-Location (Split-Path -Parent $PSScriptRoot)

Write-Host "== ReservaBot: setup Windows =="

$versionOutput = python -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')"
if ([version]$versionOutput -lt [version]"3.13") {
    throw "Python $versionOutput detectado. Instale/ative Python 3.13+ antes de continuar."
}

if (-not (Test-Path ".venv")) {
    python -m venv .venv
}

& ".\.venv\Scripts\python.exe" -m pip install --upgrade pip
& ".\.venv\Scripts\python.exe" -m pip install -r requirements.txt
& ".\.venv\Scripts\python.exe" setup_project.py

& ".\.venv\Scripts\python.exe" preflight.py
if ($TestarGroq) {
    & ".\.venv\Scripts\python.exe" scripts\check_groq.py --chat
}

Write-Host "Setup concluido."
