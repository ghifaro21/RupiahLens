@echo off
setlocal
cd /d "%~dp0"
set "PYTHON=%USERPROFILE%\envs\rupiahlens\Scripts\python.exe"
if exist ".venv\Scripts\python.exe" set "PYTHON=%CD%\.venv\Scripts\python.exe"
if not exist "%PYTHON%" (
    echo Siapkan Python 3.12 sesuai petunjuk README.md.
    pause
    exit /b 1
)
"%PYTHON%" -m streamlit run app.py --server.address=127.0.0.1 --browser.gatherUsageStats=false
if errorlevel 1 pause
