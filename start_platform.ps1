# Script de Inicio Rápido para Windows (SIPGI-IA)
Write-Host "=====================================================================" -ForegroundColor Cyan
Write-Host " INICIANDO PLATAFORMA SIPGI-IA (Backend FastAPI + Frontend React)    " -ForegroundColor Cyan
Write-Host "=====================================================================" -ForegroundColor Cyan

$env:PYTHONPATH = "$PSScriptRoot\backend"

Start-Process -FilePath "$PSScriptRoot\.venv\Scripts\uvicorn.exe" `
    -ArgumentList "app.main:app --host 127.0.0.1 --port 8000" `
    -WorkingDirectory "$PSScriptRoot\backend"

Write-Host "Backend API iniciado en: http://127.0.0.1:8000 (Swagger Docs: http://127.0.0.1:8000/docs)" -ForegroundColor Green

Set-Location "$PSScriptRoot\frontend"
npm run dev

