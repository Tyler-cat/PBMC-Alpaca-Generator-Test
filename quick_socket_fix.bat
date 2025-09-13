@echo off
title Quick Socket Fix - PBMC Web App

echo ==========================================
echo         Quick Socket Fix - PBMC
echo ==========================================
echo.

echo [1/3] Testing Python socket permissions...
python -c "
import socket
import sys

def test_socket(host, port):
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        s.bind((host, port))
        s.close()
        print(f'+ Socket test passed for {host}:{port}')
        return True
    except Exception as e:
        print(f'- Socket test failed for {host}:{port} - {e}')
        return False

# Test different configurations
hosts = [('127.0.0.1', 'localhost'), ('0.0.0.0', 'all_interfaces')]
ports = [5000, 5001, 5002]

working_config = None
for host, name in hosts:
    for port in ports:
        if test_socket(host, port):
            working_config = (host, port)
            break
    if working_config:
        break

if working_config:
    print(f'Best configuration: {working_config[0]}:{working_config[1]}')
    sys.exit(0)
else:
    print('No working socket configuration found')
    sys.exit(1)
"

if errorlevel 1 (
    echo.
    echo [2/3] Socket test failed - applying Windows fixes...
    
    :: Check if running as administrator
    net session >nul 2>&1
    if errorlevel 1 (
        echo ERROR: Administrator privileges required for network fixes
        echo Please right-click this script and select "Run as administrator"
        pause
        exit /b 1
    )
    
    :: Apply network fixes
    netsh winsock reset >nul 2>&1
    netsh int ip reset >nul 2>&1
    
    echo + Network stack reset applied
    echo WARNING: Computer restart recommended for full effect
    
) else (
    echo + Socket permissions are working
)

echo.
echo [3/3] Creating minimal startup script...

:: Create ultra-minimal startup
(
echo @echo off
echo title PBMC Web - Minimal Start
echo.
echo call venv\Scripts\activate.bat
echo pip install flask flask-cors python-dotenv --quiet
echo.
echo echo Starting web application...
echo python -c "
echo import os
echo os.environ['FLASK_ENV'] = 'production'
echo from web_app import app, socketio
echo.
echo # Try minimal configuration
echo try:
echo     print('Starting on 127.0.0.1:5000...')
echo     socketio.run(app, host='127.0.0.1', port=5000, debug=False^)
echo except Exception as e:
echo     print(f'Port 5000 failed: {e}'^)
echo     try:
echo         print('Trying 127.0.0.1:8080...')
echo         socketio.run(app, host='127.0.0.1', port=8080, debug=False^)
echo     except Exception as e2:
echo         print(f'Port 8080 failed: {e2}'^)
echo         print('All startup attempts failed'^)
echo "
echo.
echo pause
) > web_minimal.bat

echo + Minimal startup script created: web_minimal.bat
echo.

echo ==========================================
echo              Quick Fix Complete
echo ==========================================
echo.
echo Try these in order:
echo 1. Run: web_minimal.bat
echo 2. If fails, restart computer and try again
echo 3. If still fails, run this script as Administrator
echo.
pause