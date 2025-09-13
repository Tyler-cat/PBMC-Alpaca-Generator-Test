@echo off
chcp 65001 >nul 2>&1
title PBMC Medical Paper Training Data Generator - Web Application Launcher

:: Enable delayed variable expansion and error handling
setlocal EnableDelayedExpansion

echo.
echo ========================================================
echo   PBMC Medical Paper Training Data Generator - Web Launcher
echo ========================================================
echo.

:: Add error handling - if any step fails, don't exit immediately
set "ERROR_OCCURRED=0"

:: Set project root directory
set PROJECT_DIR=%~dp0
echo Working directory: %PROJECT_DIR%
cd /d "%PROJECT_DIR%"

:: Verify required files exist
if not exist "web_app.py" (
    echo ERROR: web_app.py not found in current directory
    echo Please ensure you're running this script from the correct location
    set ERROR_OCCURRED=1
    goto :error_exit
)

:: Check if Python is installed
echo Checking Python installation...
python --version >nul 2>&1
if errorlevel 1 (
    echo Trying Python launcher...
    py --version >nul 2>&1
    if errorlevel 1 (
        echo Error: Python not found, please install Python 3.8+
        echo Download: https://www.python.org/downloads/
        set ERROR_OCCURRED=1
        goto :error_exit
    ) else (
        echo Python Launcher found, using 'py' command
        set PYTHON_CMD=py
    )
) else (
    echo Python found, using 'python' command
    set PYTHON_CMD=python
)

echo Python version info:
%PYTHON_CMD% --version
echo.

:: Check if virtual environment exists and is valid
echo Checking virtual environment...
if not exist "venv\Scripts\activate.bat" (
    echo.
    echo Virtual environment not found or invalid, creating new one...
    if exist "venv" (
        echo Removing existing incomplete venv...
        rmdir /s /q "venv" 2>nul
    )
    
    %PYTHON_CMD% -m venv venv
    if errorlevel 1 (
        echo Failed to create virtual environment
        echo This might be due to permissions or Python installation issues
        set ERROR_OCCURRED=1
        goto :error_exit
    )
    echo Virtual environment created successfully
)

:: Activate virtual environment
echo.
echo Activating virtual environment...
call venv\Scripts\activate.bat
if errorlevel 1 (
    echo Failed to activate virtual environment, recreating...
    rmdir /s /q "venv" 2>nul
    %PYTHON_CMD% -m venv venv
    if errorlevel 1 (
        echo Failed to recreate virtual environment
        set ERROR_OCCURRED=1
        goto :error_exit
    )
    echo Virtual environment recreated, activating...
    call venv\Scripts\activate.bat
    if errorlevel 1 (
        echo Final activation attempt failed
        set ERROR_OCCURRED=1
        goto :error_exit
    )
)

echo Virtual environment activated: %VIRTUAL_ENV%
echo.

:: Upgrade pip (non-critical step, failure doesn't exit)
echo Upgrading pip...
python -m pip install --upgrade pip --quiet --no-warn-script-location
echo.

:: Check and install web application dependencies
echo Checking web application dependencies...

:: Check if web_requirements.txt exists
if not exist "web_requirements.txt" (
    echo Creating web_requirements.txt file...
    (
        echo flask^>=2.3.3
        echo flask-socketio^>=5.3.6
        echo flask-cors^>=4.0.0
        echo werkzeug^>=2.3.7
        echo python-socketio^>=5.9.0
        echo eventlet^>=0.33.3
        echo PyPDF2^>=3.0.1
        echo python-docx^>=0.8.11
        echo striprtf^>=0.0.26
        echo markupsafe^>=2.1.3
    ) > web_requirements.txt
    echo web_requirements.txt created successfully
)

:: Install dependencies with better error handling
echo Installing web application dependencies...
pip install -r web_requirements.txt --quiet --no-warn-script-location >nul 2>&1
if errorlevel 1 (
    echo WARNING: Standard installation failed, trying Chinese mirror...
    pip install -r web_requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple --quiet --no-warn-script-location >nul 2>&1
    if errorlevel 1 (
        echo WARNING: Mirror installation also failed, trying essential packages...
        pip install flask flask-socketio flask-cors --quiet --no-warn-script-location >nul 2>&1
        if errorlevel 1 (
            echo ERROR: Cannot install essential Flask packages
            set ERROR_OCCURRED=1
            goto :error_exit
        )
        echo Essential Flask packages installed
    ) else (
        echo Web dependencies installed successfully ^(Chinese mirror^)
    )
) else (
    echo Web application dependencies installed successfully
)

:: Check core application dependencies (non-critical, failure doesn't exit application)
if exist "requirements_win.txt" (
    echo.
    echo Checking core application dependencies ^(Windows optimized^)...
    pip install -r requirements_win.txt --quiet --no-warn-script-location >nul 2>&1
    if errorlevel 1 (
        echo Core dependency installation failed, trying individual packages...
        pip install loguru rich click psutil python-dotenv requests --quiet --no-warn-script-location >nul 2>&1
        if errorlevel 1 (
            echo WARNING: Core dependency installation failed, web app will run in simulation mode
        ) else (
            echo Core dependencies installed individually
        )
    ) else (
        echo Core application dependencies installed successfully
    )
) else (
    echo.
    echo Installing essential core dependencies...
    pip install loguru rich click psutil python-dotenv requests --quiet --no-warn-script-location >nul 2>&1
    if errorlevel 1 (
        echo WARNING: Core dependency installation failed, web app will run in simulation mode
    ) else (
        echo Essential dependencies installed successfully
    )
)

:: Create necessary directories
echo.
echo Creating necessary directories...
if not exist "web_temp" mkdir web_temp
if not exist "web_output" mkdir web_output
if not exist "web_uploads" mkdir web_uploads
if not exist "logs" mkdir logs
echo Directory creation completed

:: Check environment configuration
echo.
echo Checking environment configuration...
if not exist ".env" (
    if exist ".env.example" (
        echo Copying environment configuration template...
        copy ".env.example" ".env" >nul 2>&1
        if not errorlevel 1 (
            echo .env file created, please modify API configuration as needed
        ) else (
            echo WARNING: Could not copy .env.example
        )
    ) else (
        echo .env configuration file not found, web app will use default configuration
    )
) else (
    echo Environment configuration file exists
)

:: Start web application
echo.
echo ========================================================
echo                Starting Web Application
echo ========================================================
echo.
echo Access URL: http://localhost:5000
echo ^(Alternative ports will be tried if 5000 is unavailable^)
echo LAN URL: http://%COMPUTERNAME%.local:5000
echo.
echo Instructions:
echo    1. Open browser and visit the above URL
echo    2. Upload paper files ^(supports PDF, DOCX, TXT formats^)
echo    3. Configure generation parameters and start processing
echo    4. Download generated Alpaca training data
echo.
echo Press Ctrl+C to stop the server
echo ========================================================
echo.

:: Start application
echo Starting application...
python web_app.py
set EXIT_CODE=!errorlevel!

:: Cleanup after application stops
echo.
echo ========================================================
if !EXIT_CODE! EQU 0 (
    echo Web application stopped normally
) else (
    echo Web application stopped with exit code: !EXIT_CODE!
)
echo ========================================================
echo.

:: Ask if virtual environment should remain active
set /p keep_env=Keep virtual environment active? (y/N): 
if /i "!keep_env!"=="y" (
    echo.
    echo Virtual environment remains active
    echo Manual deactivation: deactivate
    echo Restart: python web_app.py
    echo.
    echo Opening command prompt in current environment...
    cmd /k
) else (
    echo.
    echo Deactivating virtual environment...
    call deactivate 2>nul
    echo Virtual environment deactivated
)

goto :normal_exit

:error_exit
echo.
echo ========================================================
echo                   ERROR OCCURRED
echo ========================================================
echo.
echo The application failed to start properly.
echo Common solutions:
echo   - Run as Administrator
echo   - Check Python installation
echo   - Verify internet connection
echo   - Check antivirus/firewall settings
echo.
echo For detailed diagnosis, run: debug_start.bat
echo.

:normal_exit
echo.
echo Thank you for using PBMC Medical Paper Training Data Generator!
echo.
pause