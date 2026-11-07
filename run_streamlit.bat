@echo off
cd /d "%~dp0"
echo ==============================================================================
echo Iniciando SIPGI-IA: Sistema Inteligente de Prediccion Geoespacial (Streamlit)
echo ==============================================================================
echo.
call .venv\Scripts\activate.bat
streamlit run streamlit_app\inicio.py
pause
