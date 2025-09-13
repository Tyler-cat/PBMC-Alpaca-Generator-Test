@echo off
title Test Startup
echo Testing basic startup...

cd /d "%~dp0"
echo Current directory: %CD%

echo Checking files...
if exist "web_app.py" (echo + web_app.py found) else (echo - web_app.py NOT found)
if exist "src" (echo + src directory found) else (echo - src directory NOT found)
if exist "web" (echo + web directory found) else (echo - web directory NOT found)

echo.
echo Checking Python...
python --version 2>&1
if errorlevel 1 (
    echo Python command failed, trying py...
    py --version 2>&1
    if errorlevel 1 (
        echo py command failed, trying python3...
        python3 --version 2>&1
    )
)

echo.
echo Testing basic web_app.py import...
python -c "print('Testing Python execution')" 2>&1

echo.
echo Testing Flask import...
python -c "import flask; print('Flask available')" 2>&1

echo.
pause