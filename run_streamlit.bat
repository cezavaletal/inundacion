@echo off
cd /d "%~dp0"
echo ==============================================================================
echo Iniciando SIPGI-IA: Ecosistema Completo (FastAPI + Angular + Streamlit)
echo ==============================================================================
echo.

:: 1. Verificar y levantar Backend FastAPI en puerto 8000 si no esta activo
netstat -ano | findstr ":8000" >nul
if %errorlevel% neq 0 (
    echo [1/3] Levantando Backend FastAPI REST (http://localhost:8000)...
    start "SIPGI-IA - FastAPI Backend" cmd /k "cd /d "%~dp0" && call .venv\Scripts\activate.bat && set PYTHONPATH=backend;. && uvicorn app.main:app --app-dir backend --port 8000 --reload"
) else (
    echo [1/3] Backend FastAPI ya esta activo en puerto 8000.
)

:: 2. Verificar y levantar Portal Gerencial Angular en puerto 4200 si no esta activo
netstat -ano | findstr ":4200" >nul
if %errorlevel% neq 0 (
    echo [2/3] Levantando Portal Gerencial Angular (http://localhost:4200)...
    start "SIPGI-IA - Portal Gerencial Angular" cmd /k "cd /d "%~dp0front-gerencia" && npm start"
) else (
    echo [2/3] Portal Gerencial Angular ya esta activo en puerto 4200.
)

:: 3. Iniciar Plataforma Streamlit
echo [3/3] Iniciando Laboratorio Cientifico Streamlit (http://localhost:8501)...
echo.
call .venv\Scripts\activate.bat
set PYTHONPATH=backend;.
streamlit run streamlit_app\inicio.py
pause
