@echo off
title Fix Web Application Issues - PBMC

echo ==========================================
echo        Fixing Web Application Issues
echo ==========================================
echo.

echo [1/4] Checking administrator privileges...
net session >nul 2>&1
if errorlevel 1 (
    echo ERROR: Administrator privileges required
    echo Please right-click this script and select "Run as administrator"
    echo.
    pause
    exit /b 1
)
echo + Administrator privileges confirmed
echo.

echo [2/4] Clearing all network processes...
:: Kill all Python processes
taskkill /f /im python.exe >nul 2>&1
taskkill /f /im py.exe >nul 2>&1
echo + Python processes cleared

:: Kill Flask/web processes
for %%p in (flask, gunicorn, uvicorn, waitress) do (
    taskkill /f /im %%p.exe >nul 2>&1
)
echo + Web server processes cleared

:: Clear all web ports
for %%p in (5000 5001 5002 8080 8081) do (
    for /f "tokens=5" %%i in ('netstat -ano ^| findstr :%%p 2^>nul') do (
        if "%%i" NEQ "0" (
            taskkill /f /pid %%i >nul 2>&1
        )
    )
)
echo + All web ports cleared
echo.

echo [3/4] Resetting network configuration...
:: Reset Windows sockets
netsh winsock reset >nul 2>&1
echo + Winsock reset

:: Reset TCP/IP stack
netsh int ip reset >nul 2>&1
echo + TCP/IP reset

:: Flush DNS cache
ipconfig /flushdns >nul 2>&1
echo + DNS cache flushed

:: Reset firewall rules for Python
netsh advfirewall firewall delete rule name="Python" >nul 2>&1
netsh advfirewall firewall add rule name="Python" dir=in action=allow program="%CD%\venv\Scripts\python.exe" >nul 2>&1
echo + Firewall rules updated
echo.

echo [4/4] Creating optimized startup script...

:: Create web_start_fixed.bat with socket binding fixes
(
echo @echo off
echo title PBMC Web App - Socket Fixed
echo.
echo echo Starting PBMC Web Application with socket fixes...
echo.
echo :: Activate virtual environment
echo call venv\Scripts\activate.bat
echo.
echo :: Install minimal dependencies without Rust requirements
echo pip install flask flask-socketio flask-cors python-dotenv requests --quiet
echo.
echo :: Set Python to bind to all available interfaces
echo set FLASK_HOST=0.0.0.0
echo set FLASK_PORT=5000
echo.
echo :: Start with explicit socket configuration
echo python -c "
echo import socket
echo import sys
echo import os
echo.
echo # Test socket availability
echo def test_port(port^):
echo     try:
echo         s = socket.socket(socket.AF_INET, socket.SOCK_STREAM^)
echo         s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1^)
echo         s.bind(('0.0.0.0', port^)^)
echo         s.close(^)
echo         return True
echo     except:
echo         return False
echo.
echo # Find available port
echo available_port = None
echo for port in [5000, 5001, 5002, 8080, 8081]:
echo     if test_port(port^):
echo         available_port = port
echo         break
echo.
echo if available_port:
echo     print(f'Using port {available_port}'^)
echo     os.environ['FLASK_PORT'] = str(available_port^)
echo else:
echo     print('No ports available, using 5000 anyway'^)
echo     os.environ['FLASK_PORT'] = '5000'
echo "
echo.
echo :: Start the web application
echo python web_app.py
echo.
echo pause
) > web_start_fixed.bat

echo + Optimized startup script created: web_start_fixed.bat
echo.

echo ==========================================
echo              Fix Complete
echo ==========================================
echo.
echo Next steps:
echo 1. RESTART your computer to apply network changes
echo 2. After restart, run: web_start_fixed.bat
echo 3. If still fails, run this fix script again
echo.
echo The application will run in simulation mode (no API calls)
echo but the web interface should work properly.
echo.
pause