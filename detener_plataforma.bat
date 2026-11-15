@echo off
title SIPGI-IA - Detener Plataforma
cd /d "%~dp0"

echo ==============================================================================
echo  DETENIENDO SERVICIOS SIPGI-IA (Puertos 8000, 4200, 8501)...
echo ==============================================================================
echo.

powershell -Command "$ports = @(8000, 4200, 8501); foreach ($p in $ports) { $conns = Get-NetTCPConnection -LocalPort $p -ErrorAction SilentlyContinue; foreach ($c in $conns) { if ($c.OwningProcess -gt 0) { Write-Host 'Deteniendo proceso PID' $c.OwningProcess 'en puerto' $p -ForegroundColor Yellow; Stop-Process -Id $c.OwningProcess -Force -ErrorAction SilentlyContinue } } }"

echo.
echo ==============================================================================
echo  Todos los servicios de SIPGI-IA han sido detenidos correctamente.
echo ==============================================================================
pause
