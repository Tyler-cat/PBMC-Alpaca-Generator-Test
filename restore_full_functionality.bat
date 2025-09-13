@echo off
title Restore Full PBMC Functionality

echo ==========================================
echo    Restoring Full PBMC Functionality
echo ==========================================
echo.

echo [1/5] Activating virtual environment...
call venv\Scripts\activate.bat
if errorlevel 1 (
    echo ERROR: Failed to activate virtual environment
    pause
    exit /b 1
)
echo + Virtual environment activated
echo.

echo [2/5] Upgrading pip and core tools...
python -m pip install --upgrade pip setuptools wheel --quiet
echo + Core tools upgraded
echo.

echo [3/5] Installing full PBMC dependencies...
echo This may take a few minutes and will attempt multiple installation strategies...
echo.

:: Try the full requirements first
echo Attempting full dependency installation...
pip install -r requirements_win_full.txt --quiet --no-warn-script-location
if errorlevel 1 (
    echo Standard installation failed, trying with pre-compiled wheels...
    
    :: Try with pre-compiled wheels
    pip install --only-binary=all -r requirements_win_full.txt --quiet --no-warn-script-location
    if errorlevel 1 (
        echo Pre-compiled installation failed, trying individual packages...
        
        :: Install core packages individually
        pip install loguru rich click psutil python-dotenv requests --quiet --no-warn-script-location
        pip install pydantic==2.5.2 --quiet --no-warn-script-location
        pip install tenacity aiofiles --quiet --no-warn-script-location
        pip install httpx --quiet --no-warn-script-location
        
        :: Try aiohttp with fallback
        pip install aiohttp --quiet --no-warn-script-location
        if errorlevel 1 (
            echo WARNING: aiohttp installation failed - will use synchronous HTTP client
        ) else (
            echo + aiohttp installed successfully
        )
        
    ) else (
        echo + Full dependencies installed with pre-compiled wheels
    )
) else (
    echo + Full dependencies installed successfully
)
echo.

echo [4/5] Testing PBMC core module imports...
python -c "
import sys
print('Testing core imports...')

try:
    import loguru
    print('+ loguru imported successfully')
except Exception as e:
    print(f'- loguru import failed: {e}')

try:
    import pydantic
    print(f'+ pydantic {pydantic.VERSION} imported successfully')
except Exception as e:
    print(f'- pydantic import failed: {e}')

try:
    import aiohttp
    print('+ aiohttp imported successfully')
except Exception as e:
    print(f'- aiohttp import failed: {e}')
    print('  Will use synchronous HTTP client')

try:
    import rich
    print('+ rich imported successfully')
except Exception as e:
    print(f'- rich import failed: {e}')

try:
    import click
    print('+ click imported successfully')
except Exception as e:
    print(f'- click import failed: {e}')

try:
    import tenacity
    print('+ tenacity imported successfully')
except Exception as e:
    print(f'- tenacity import failed: {e}')

try:
    from pathlib import Path
    src_path = Path('src')
    if src_path.exists():
        sys.path.insert(0, str(src_path.absolute()))
        
        # Test PBMC core imports
        try:
            from config import load_config
            print('+ config module imported successfully')
        except Exception as e:
            print(f'- config module import failed: {e}')
            
        try:
            from api_client import APIClientFactory
            print('+ api_client module imported successfully')
        except Exception as e:
            print(f'- api_client module import failed: {e}')
            
        try:
            from file_processor import FileProcessor
            print('+ file_processor module imported successfully')
        except Exception as e:
            print(f'- file_processor module import failed: {e}')
    else:
        print('! src directory not found - PBMC core modules not available')
        
except Exception as e:
    print(f'Error testing PBMC imports: {e}')

print('Import testing completed.')
"
echo.

echo [5/5] Testing web application with restored functionality...
echo Starting web application to test full functionality...
echo You should see 'PBMC core modules loaded successfully' instead of simulation mode
echo.
echo Press Ctrl+C to stop the test and continue...
echo.

python web_app.py

echo.
echo ==========================================
echo     Functionality Restoration Complete
echo ==========================================
echo.
echo Status check:
echo - If you saw "PBMC core modules loaded successfully": SUCCESS
echo - If you saw "Web interface running in simulation mode": Partial success
echo.
echo Next steps:
echo 1. Test file upload and processing
echo 2. Verify API configuration 
echo 3. Test question generation with real APIs
echo.
pause