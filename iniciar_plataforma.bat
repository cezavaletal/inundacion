@echo off
title SIPGI-IA - Plataforma Integral
cd /d "%~dp0"

echo ==============================================================================
echo  INICIANDO PLATAFORMA INTEGRAL SIPGI-IA
echo  [1] FastAPI Backend REST       : http://localhost:8000 (Docs: /docs)
echo  [2] Portal Gerencial Angular    : http://localhost:4200
echo  [3] Laboratorio Streamlit       : http://localhost:8501
echo  (Nota: Aplicacion obsoleta en puerto 5173 desactivada)
echo ==============================================================================
echo.

:: 1. Verificar y levantar Backend FastAPI (Puerto 8000)
netstat -ano | findstr ":8000 " | findstr "LISTENING" >nul 2>&1
if %errorlevel% neq 0 (
    echo [1/3] Iniciando Backend FastAPI en http://localhost:8000...
    start "SIPGI-IA - [1/3] Backend FastAPI (8000)" cmd /k "cd /d "%~dp0" && set PYTHONPATH=%~dp0backend;%~dp0 && call .venv\Scripts\activate.bat && uvicorn app.main:app --app-dir backend --port 8000 --reload"
) else (
    echo [1/3] Backend FastAPI ya esta activo en http://localhost:8000
)

:: 2. Verificar y levantar Portal Gerencial Angular (Puerto 4200)
netstat -ano | findstr ":4200 " | findstr "LISTENING" >nul 2>&1
if %errorlevel% neq 0 (
    echo [2/3] Iniciando Portal Gerencial Angular en http://localhost:4200...
    start "SIPGI-IA - [2/3] Portal Gerencial Angular (4200)" cmd /k "cd /d "%~dp0front-gerencia" && npm start"
) else (
    echo [2/3] Portal Gerencial Angular ya esta activo en http://localhost:4200
)

:: 3. Verificar y levantar Laboratorio Cientifico Streamlit (Puerto 8501)
netstat -ano | findstr ":8501 " | findstr "LISTENING" >nul 2>&1
if %errorlevel% neq 0 (
    echo [3/3] Iniciando Laboratorio Cientifico Streamlit en http://localhost:8501...
    start "SIPGI-IA - [3/3] Streamlit (8501)" cmd /k "cd /d "%~dp0" && set PYTHONPATH=%~dp0backend;%~dp0 && call .venv\Scripts\activate.bat && streamlit run streamlit_app\inicio.py --server.port 8501"
) else (
    echo [3/3] Streamlit ya esta activo en http://localhost:8501
)

echo.
echo ==============================================================================
echo  ECOSISTEMA ACTIVO Y OPERACIONAL:
echo ==============================================================================
echo   * Portal Gerencial (Angular):     http://localhost:4200
echo   * Laboratorio Cientifico:         http://localhost:8501
echo   * API REST / Documentacion:       http://localhost:8000/docs
echo ==============================================================================
echo.
echo Presione cualquier tecla para abrir los enlaces en su navegador o cerrar este menu...
pause >nul

start http://localhost:4200
start http://localhost:8501
