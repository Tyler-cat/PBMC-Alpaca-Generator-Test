@echo off
title Port Cleanup Tool - PBMC Web Application

echo ========================================
echo          Port Cleanup Tool
echo ========================================
echo.

:: Require administrator privileges
echo Checking administrator privileges...
net session >nul 2>&1
if errorlevel 1 (
    echo ERROR: Administrator privileges required to clear ports
    echo Please right-click this script and select "Run as administrator"
    echo.
    pause
    exit /b 1
)
echo + Administrator privileges confirmed
echo.

:: Check common port usage
echo Checking port usage status...
echo.

set "PORTS=5000 5001 5002 8080 8081"

for %%p in (%PORTS%) do (
    echo Checking port %%p ...
    netstat -ano | findstr :%%p >nul 2>&1
    if not errorlevel 1 (
        echo   Port %%p is occupied
        for /f "tokens=5" %%i in ('netstat -ano ^| findstr :%%p') do (
            if "%%i" NEQ "0" (
                echo   Process ID: %%i
                for /f "tokens=1" %%j in ('tasklist ^| findstr %%i 2^>nul') do (
                    echo   Process name: %%j
                )
            )
        )
    ) else (
        echo   + Port %%p is available
    )
    echo.
)

echo ========================================
echo           Cleanup Options
echo ========================================
echo.
echo 1. Kill Python processes
echo 2. Kill Flask/Web server processes
echo 3. Force clear ports 5000-5002
echo 4. Kill all Python web processes
echo 5. Restart network services
echo 6. Show detailed port information
echo 0. Exit
echo.

:menu
set /p choice=Please select operation (0-6): 

if "%choice%"=="1" goto :kill_python
if "%choice%"=="2" goto :kill_flask
if "%choice%"=="3" goto :kill_ports
if "%choice%"=="4" goto :kill_all_web
if "%choice%"=="5" goto :restart_network
if "%choice%"=="6" goto :show_ports
if "%choice%"=="0" goto :end
echo Invalid selection, please try again
goto :menu

:kill_python
echo.
echo Terminating Python processes...
tasklist | findstr python.exe >nul 2>&1
if not errorlevel 1 (
    taskkill /f /im python.exe >nul 2>&1
    if errorlevel 1 (
        echo ! Some Python processes may not be terminated
    ) else (
        echo + Python processes terminated
    )
) else (
    echo + No Python processes found
)

tasklist | findstr py.exe >nul 2>&1
if not errorlevel 1 (
    taskkill /f /im py.exe >nul 2>&1
    echo + Python Launcher processes terminated
)
echo.
goto :menu

:kill_flask
echo.
echo Terminating Flask/Web server processes...
for %%p in (flask, gunicorn, uvicorn, waitress) do (
    tasklist | findstr %%p.exe >nul 2>&1
    if not errorlevel 1 (
        taskkill /f /im %%p.exe >nul 2>&1
        echo + %%p processes terminated
    )
)
echo.
goto :menu

:kill_ports
echo.
echo Force clearing ports 5000-5002...
for %%p in (5000 5001 5002) do (
    echo Clearing port %%p ...
    for /f "tokens=5" %%i in ('netstat -ano ^| findstr :%%p 2^>nul') do (
        if "%%i" NEQ "0" (
            taskkill /f /pid %%i >nul 2>&1
            if not errorlevel 1 (
                echo   + Process %%i terminated
            )
        )
    )
)
echo.
goto :menu

:kill_all_web
echo.
echo Clearing all possible web service processes...

:: Common web servers and Python processes
set "PROCESSES=python.exe py.exe flask.exe gunicorn.exe uvicorn.exe waitress-serve.exe node.exe"

for %%p in (%PROCESSES%) do (
    tasklist | findstr %%p >nul 2>&1
    if not errorlevel 1 (
        echo Terminating %%p ...
        taskkill /f /im %%p >nul 2>&1
        if not errorlevel 1 (
            echo   + %%p terminated
        )
    )
)

:: Clear ports
for %%p in (5000 5001 5002 8080 8081) do (
    for /f "tokens=5" %%i in ('netstat -ano ^| findstr :%%p 2^>nul') do (
        if "%%i" NEQ "0" (
            taskkill /f /pid %%i >nul 2>&1
        )
    )
)

echo + Web process cleanup completed
echo.
goto :menu

:restart_network
echo.
echo Restarting network related services...
echo This may take a few seconds...

:: Restart network related services
net stop "HTTP" >nul 2>&1
net start "HTTP" >nul 2>&1

:: Flush DNS
ipconfig /flushdns >nul 2>&1
echo + DNS cache cleared

:: Reset TCP/IP stack (optional)
echo.
set /p reset_tcp=Reset TCP/IP stack? This requires computer restart (y/N): 
if /i "%reset_tcp%"=="y" (
    netsh int ip reset >nul 2>&1
    netsh winsock reset >nul 2>&1
    echo + TCP/IP stack reset
    echo ! Please restart computer to complete reset
) else (
    echo + Network service restart completed
)
echo.
goto :menu

:show_ports
echo.
echo ========================================
echo           Detailed Port Info
echo ========================================
echo.

echo All listening ports:
netstat -ano | findstr LISTENING
echo.

echo Common ports detailed information:
for %%p in (5000 5001 5002 8080 8081) do (
    echo Port %%p:
    netstat -ano | findstr :%%p
    echo.
)

echo.
pause
goto :menu

:end
echo.
echo Port cleanup completed!
echo.
echo Recommended actions:
echo 1. Wait 10-15 seconds for system to fully release ports
echo 2. Re-run start_simple.bat
echo 3. If problems persist, consider restarting computer
echo.
pause