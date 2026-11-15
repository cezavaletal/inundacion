# Launcher integral para la plataforma SIPGI-IA (FastAPI + Angular + Streamlit)
Set-Location -Path $PSScriptRoot

Write-Host "==============================================================================" -ForegroundColor Cyan
Write-Host "Iniciando SIPGI-IA: Ecosistema Completo (FastAPI + Angular + Streamlit)" -ForegroundColor Green
Write-Host "==============================================================================" -ForegroundColor Cyan
Write-Host ""

# 1. Iniciar Backend FastAPI (Puerto 8000) si no está activo
$port8000 = Get-NetTCPConnection -LocalPort 8000 -ErrorAction SilentlyContinue
if (-not $port8000) {
    Write-Host "[1/3] Levantando Backend FastAPI REST en http://localhost:8000..." -ForegroundColor Yellow
    Start-Process powershell -ArgumentList "-NoExit", "-Command", "Set-Location '$PSScriptRoot'; `$env:PYTHONPATH = '$PSScriptRoot\backend;$PSScriptRoot'; & '$PSScriptRoot\.venv\Scripts\uvicorn.exe' app.main:app --app-dir backend --port 8000 --reload"
} else {
    Write-Host "[1/3] Backend FastAPI ya está activo en http://localhost:8000." -ForegroundColor DarkGreen
}

# 2. Iniciar Portal Gerencial Angular (Puerto 4200) si no está activo
$port4200 = Get-NetTCPConnection -LocalPort 4200 -ErrorAction SilentlyContinue
if (-not $port4200) {
    Write-Host "[2/3] Levantando Portal Gerencial Angular en http://localhost:4200..." -ForegroundColor Yellow
    Start-Process powershell -ArgumentList "-NoExit", "-Command", "Set-Location '$PSScriptRoot\front-gerencia'; npm start"
} else {
    Write-Host "[2/3] Portal Gerencial Angular ya está activo en http://localhost:4200." -ForegroundColor DarkGreen
}

# 3. Iniciar Plataforma Streamlit (Puerto 8501)
Write-Host "[3/3] Iniciando Laboratorio Científico Streamlit en http://localhost:8501..." -ForegroundColor Cyan
Write-Host ""
$env:PYTHONPATH = "backend;."
& ".\.venv\Scripts\streamlit.exe" run ".\streamlit_app\inicio.py"
