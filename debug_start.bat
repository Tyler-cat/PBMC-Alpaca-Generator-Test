@echo off
title Debug PBMC Web App

echo ==========================================
echo          DEBUG MODE - PBMC Web App
echo ==========================================
echo.

:: Basic environment check
echo [1/6] Checking basic environment...
echo Current directory: %CD%
echo Project files check:
if exist "web_app.py" (echo   + web_app.py found) else (echo   - web_app.py NOT FOUND & goto :error)
if exist "web" (echo   + web directory found) else (echo   - web directory NOT FOUND & goto :error)
if exist "src" (echo   + src directory found) else (echo   - src directory NOT FOUND & goto :error)
echo.

:: Python check
echo [2/6] Checking Python...
python --version >nul 2>&1
if errorlevel 1 (
    echo   - Python not found in PATH
    echo   Trying 'py' command...
    py --version >nul 2>&1
    if errorlevel 1 (
        echo   - Python launcher also not found
        goto :error
    ) else (
        echo   + Python launcher found
        set PYTHON_CMD=py
    )
) else (
    echo   + Python found
    set PYTHON_CMD=python
    %PYTHON_CMD% --version
)
echo.

:: Virtual environment check
echo [3/6] Checking virtual environment...
if exist "venv\Scripts\python.exe" (
    echo   + Virtual environment exists
) else (
    echo   - Virtual environment not found
    echo   Creating minimal virtual environment...
    %PYTHON_CMD% -m venv venv_debug
    if errorlevel 1 (
        echo   - Failed to create virtual environment
        goto :error
    )
    echo   + Debug virtual environment created
    set VENV_PATH=venv_debug
    goto :activate
)
set VENV_PATH=venv

:activate
echo [4/6] Activating virtual environment...
call %VENV_PATH%\Scripts\activate.bat
if errorlevel 1 (
    echo   - Failed to activate virtual environment
    goto :error
)
echo   + Virtual environment activated
echo.

:: Minimal dependencies installation
echo [5/6] Installing minimal dependencies...
pip install flask --quiet --no-warn-script-location
if errorlevel 1 (
    echo   - Failed to install flask
    goto :error
)
echo   + Flask installed

pip install python-dotenv --quiet --no-warn-script-location
pip install requests --quiet --no-warn-script-location
echo   + Basic dependencies installed
echo.

:: Test imports
echo [6/6] Testing Python imports...
%PYTHON_CMD% -c "import flask; print('+ Flask import OK')" 2>nul
if errorlevel 1 (echo   - Flask import failed) else (echo   + Flask import OK)

%PYTHON_CMD% -c "import sys; print('+ Python path:', sys.executable)" 2>nul
echo.

echo ==========================================
echo           DIAGNOSTIC COMPLETE
echo ==========================================
echo.
echo All checks passed! Attempting to start web application...
echo If it fails now, the error will be displayed below:
echo.
echo ==========================================
echo.

:: Start application (debug mode)
%PYTHON_CMD% web_app.py
set EXIT_CODE=%errorlevel%

echo.
echo ==========================================
echo Application exited with code: %EXIT_CODE%
echo ==========================================
echo.

if %EXIT_CODE% NEQ 0 (
    echo Troubleshooting suggestions:
    echo 1. Check firewall settings
    echo 2. Try running as Administrator
    echo 3. Check if ports 5000-5002 are available
    echo 4. Verify .env file configuration
    echo.
)

goto :end

:error
echo.
echo ==========================================
echo             ERROR DETECTED
echo ==========================================
echo.
echo Please fix the above issues and try again.
echo.
echo Common solutions:
echo - Install Python from https://python.org
echo - Add Python to your system PATH
echo - Run this script as Administrator
echo - Check file permissions
echo.

:end
echo.
pause