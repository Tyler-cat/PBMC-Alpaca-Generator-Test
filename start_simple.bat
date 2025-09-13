@echo off
title PBMC Simple Launcher

echo Starting PBMC Web Application...
cd /d "%~dp0"

:: Try different Python commands
python --version >nul 2>&1
if not errorlevel 1 (
    echo Using python command
    goto :run_python
)

py --version >nul 2>&1  
if not errorlevel 1 (
    echo Using py command
    set PYTHON_CMD=py
    goto :run_py
)

echo ERROR: Python not found
pause
exit /b 1

:run_python
if exist "venv\Scripts\activate.bat" (
    call venv\Scripts\activate.bat
    echo Virtual environment activated
)
python web_app.py
pause
exit /b 0

:run_py
if exist "venv\Scripts\activate.bat" (
    call venv\Scripts\activate.bat
    echo Virtual environment activated
)
py web_app.py
pause
exit /b 0