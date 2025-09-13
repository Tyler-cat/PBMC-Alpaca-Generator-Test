@echo off
title Debug Download Issue

echo ==========================================
echo       Debugging Download Issue
echo ==========================================
echo.

echo [1/3] Checking virtual environment...
call venv\Scripts\activate.bat
if errorlevel 1 (
    echo ERROR: Failed to activate virtual environment
    pause
    exit /b 1
)
echo [SUCCESS] Virtual environment activated
echo.

echo [2/3] Checking output directories and files...
echo.
echo Checking project directories:
if exist "web_temp" (
    echo [FOUND] web_temp directory exists
    dir /b /s web_temp 2>nul
) else (
    echo [MISSING] web_temp directory not found
)
echo.

if exist "web_output" (
    echo [FOUND] web_output directory exists  
    dir /b /s web_output 2>nul
) else (
    echo [MISSING] web_output directory not found
)
echo.

if exist "TRANING_DATA" (
    echo [FOUND] TRANING_DATA directory exists
    echo Contents:
    dir /b TRANING_DATA 2>nul
) else (
    echo [MISSING] TRANING_DATA directory not found
)
echo.

echo [3/3] Creating test debug utility...

:: Create a simple debug script to trace file paths
(
echo import json
echo import os
echo from pathlib import Path
echo.
echo print("=== File System Debug ===")
echo.
echo # Check web integration paths
echo web_temp = Path("web_temp")
echo if web_temp.exists():
echo     print(f"web_temp exists: {web_temp.absolute()}")
echo     for item in web_temp.rglob("*"):
echo         if item.is_file():
echo             print(f"  File: {item}")
echo.
echo web_output = Path("web_output")  
echo if web_output.exists():
echo     print(f"web_output exists: {web_output.absolute()}")
echo     for item in web_output.rglob("*"):
echo         if item.is_file():
echo             print(f"  File: {item}")
echo.
echo training_data = Path("TRANING_DATA")
echo if training_data.exists():
echo     print(f"TRANING_DATA exists: {training_data.absolute()}")
echo     for item in training_data.rglob("*"):
echo         if item.is_file():
echo             print(f"  File: {item}")
echo.
echo # Test web integration
echo try:
echo     from web_integration import web_integration
echo     print("\\n=== Web Integration Status ===")
echo     print(f"Jobs count: {len(web_integration.jobs)}")
echo     for job_id, job in web_integration.jobs.items():
echo         print(f"Job {job_id}: {job.get('status', 'unknown')}")
echo         if 'results' in job:
echo             print(f"  Results: {job['results']}")
echo         if 'output_dir' in job:
echo             output_path = Path(job['output_dir'])
echo             if output_path.exists():
echo                 print(f"  Output dir exists: {output_path}")
echo                 for file in output_path.glob("*"):
echo                     print(f"    File: {file}")
echo             else:
echo                 print(f"  Output dir missing: {output_path}")
echo except Exception as e:
echo     print(f"Error testing web integration: {e}")
echo.
echo print("=== Debug Complete ===")
) > debug_files.py

echo [SUCCESS] Debug utility created: debug_files.py
echo.

echo Running file system debug...
python debug_files.py

echo.
echo ==========================================
echo            Debug Information
echo ==========================================
echo.
echo The debug above shows:
echo 1. What directories exist in your project
echo 2. What files are actually generated
echo 3. Current job status in web integration
echo.
echo Common issues and solutions:
echo - Files generated in TRANING_DATA but not copied to job output
echo - Job output directory path mismatch
echo - File permissions preventing copy operations
echo - Alpaca conversion failing silently
echo.
echo Next step: Run web application and try processing again
echo The fix should now copy files from TRANING_DATA to job output directory
echo.
pause