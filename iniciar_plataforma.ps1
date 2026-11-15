# ==============================================================================
# Script de Inicio Integral para SIPGI-IA (PowerShell)
# Servicios: FastAPI (:8000), Portal Gerencial Angular (:4200), Streamlit (:8501)
# ==============================================================================
Set-Location -Path $PSScriptRoot

Write-Host "==============================================================================" -ForegroundColor Cyan
Write-Host "  INICIANDO PLATAFORMA INTEGRAL SIPGI-IA                                      " -ForegroundColor Green
Write-Host "  [1] FastAPI Backend REST    : http://localhost:8000                         " -ForegroundColor White
Write-Host "  [2] Portal Gerencial Angular : http://localhost:4200                        " -ForegroundColor White
Write-Host "  [3] Laboratorio Streamlit    : http://localhost:8501                        " -ForegroundColor White
Write-Host "  (Aplicacion anterior React/Vite en puerto 5173 desactivada)                 " -ForegroundColor DarkGray
Write-Host "==============================================================================" -ForegroundColor Cyan
Write-Host ""

function Test-PortListening {
    param([int]$Port)
    $conn = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
    return [bool]$conn
}

# 1. Backend FastAPI (Puerto 8000)
if (-not (Test-PortListening 8000)) {
    Write-Host "[1/3] Levantando Backend FastAPI REST en http://localhost:8000..." -ForegroundColor Yellow
    Start-Process powershell -ArgumentList "-NoExit", "-Command", "Set-Location '$PSScriptRoot'; `$env:PYTHONPATH = '$PSScriptRoot\backend;$PSScriptRoot'; & '$PSScriptRoot\.venv\Scripts\uvicorn.exe' app.main:app --app-dir backend --port 8000 --reload"
} else {
    Write-Host "[1/3] Backend FastAPI ya está activo en http://localhost:8000." -ForegroundColor Green
}

# 2. Portal Gerencial Angular (Puerto 4200)
if (-not (Test-PortListening 4200)) {
    Write-Host "[2/3] Levantando Portal Gerencial Angular en http://localhost:4200..." -ForegroundColor Yellow
    Start-Process powershell -ArgumentList "-NoExit", "-Command", "Set-Location '$PSScriptRoot\front-gerencia'; npm start"
} else {
    Write-Host "[2/3] Portal Gerencial Angular ya está activo en http://localhost:4200." -ForegroundColor Green
}

# 3. Plataforma Streamlit (Puerto 8501)
if (-not (Test-PortListening 8501)) {
    Write-Host "[3/3] Levantando Laboratorio Científico Streamlit en http://localhost:8501..." -ForegroundColor Yellow
    Start-Process powershell -ArgumentList "-NoExit", "-Command", "Set-Location '$PSScriptRoot'; `$env:PYTHONPATH = '$PSScriptRoot\backend;$PSScriptRoot'; & '$PSScriptRoot\.venv\Scripts\streamlit.exe' run '$PSScriptRoot\streamlit_app\inicio.py' --server.port 8501"
} else {
    Write-Host "[3/3] Laboratorio Científico Streamlit ya está activo en http://localhost:8501." -ForegroundColor Green
}

Write-Host ""
Write-Host "==============================================================================" -ForegroundColor Cyan
Write-Host "  PLATAFORMA ACTIVA Y OPERACIONAL                                             " -ForegroundColor Green
Write-Host "  * Portal Gerencial (Angular):     http://localhost:4200                     " -ForegroundColor Cyan
Write-Host "  * Laboratorio Científico:         http://localhost:8501                     " -ForegroundColor Cyan
Write-Host "  * Documentación Swagger API:      http://localhost:8000/docs                " -ForegroundColor Cyan
Write-Host "==============================================================================" -ForegroundColor Cyan
Write-Host ""
