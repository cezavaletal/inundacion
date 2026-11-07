# Launcher para la plataforma Streamlit SIPGI-IA
Set-Location -Path $PSScriptRoot

Write-Host "==============================================================================" -ForegroundColor Cyan
Write-Host "Iniciando SIPGI-IA: Plataforma Inteligente de Prediccion de Inundaciones" -ForegroundColor Green
Write-Host "==============================================================================" -ForegroundColor Cyan
Write-Host ""

& ".\.venv\Scripts\streamlit.exe" run ".\streamlit_app\inicio.py"
