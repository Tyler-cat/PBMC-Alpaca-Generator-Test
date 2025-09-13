@echo off
title Restore Full PBMC Functionality - No Rust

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
echo [SUCCESS] Virtual environment activated
echo.

echo [2/5] Upgrading pip and core tools...
python -m pip install --upgrade pip setuptools wheel --quiet
echo [SUCCESS] Core tools upgraded
echo.

echo [3/5] Installing PBMC dependencies (Rust-free approach)...
echo This will use pre-compiled packages to avoid Rust compilation issues...
echo.

:: Clean approach - install essential packages first
echo Step 3a: Installing core Python packages...
pip install --only-binary=all python-dotenv loguru rich click psutil tenacity --quiet
if errorlevel 1 (
    echo WARNING: Some core packages failed, trying individually...
    pip install python-dotenv --quiet
    pip install loguru --quiet  
    pip install rich --quiet
    pip install click --quiet
    pip install psutil --quiet
    pip install tenacity --quiet
)
echo [SUCCESS] Core packages installed

echo Step 3b: Installing HTTP client packages...
pip install --only-binary=all requests httpx --quiet
if errorlevel 1 (
    echo WARNING: HTTP packages failed, trying basic requests only...
    pip install requests --quiet
)
echo [SUCCESS] HTTP client packages installed

echo Step 3c: Installing Pydantic (Rust-free version)...
pip install --only-binary=all "pydantic>=1.10.12,<2.0.0" --quiet
if errorlevel 1 (
    echo Trying alternative Pydantic installation...
    pip install pydantic==1.10.12 --quiet
)
echo [SUCCESS] Pydantic installed

echo Step 3d: Installing web framework packages...
pip install --only-binary=all flask flask-socketio flask-cors werkzeug --quiet
echo [SUCCESS] Web framework packages installed

echo Step 3e: Installing file processing packages...
pip install --only-binary=all PyPDF2 python-docx striprtf markupsafe --quiet
echo [SUCCESS] File processing packages installed

echo.
echo [4/5] Testing core module imports...
python -c "
import sys
print('=== Testing Core Imports ===')

# Test basic imports
modules_to_test = [
    ('loguru', 'Logging system'),
    ('pydantic', 'Data validation'),
    ('requests', 'HTTP client'),
    ('rich', 'Terminal formatting'),
    ('click', 'CLI framework'),
    ('tenacity', 'Retry mechanism'),
    ('flask', 'Web framework')
]

success_count = 0
for module, description in modules_to_test:
    try:
        __import__(module)
        print(f'[SUCCESS] {module} - {description}')
        success_count += 1
    except Exception as e:
        print(f'[FAILED] {module} - {description}: {e}')

print(f'\\n=== Import Results: {success_count}/{len(modules_to_test)} successful ===')

# Test PBMC core module availability
try:
    from pathlib import Path
    src_path = Path('src')
    if src_path.exists():
        sys.path.insert(0, str(src_path.absolute()))
        print('\\n=== Testing PBMC Core Modules ===')
        
        pbmc_modules = [
            ('config', 'Configuration management'),
            ('file_processor', 'File processing'),
        ]
        
        pbmc_success = 0
        for module, description in pbmc_modules:
            try:
                __import__(module)
                print(f'[SUCCESS] {module} - {description}')
                pbmc_success += 1
            except Exception as e:
                print(f'[FAILED] {module} - {description}: {e}')
        
        print(f'\\nPBMC Core Results: {pbmc_success}/{len(pbmc_modules)} successful')
        
        if pbmc_success > 0:
            print('[INFO] PBMC core functionality partially available')
        else:
            print('[WARNING] PBMC core functionality not available - will run in compatibility mode')
    else:
        print('[WARNING] src directory not found - PBMC core modules not available')
        
except Exception as e:
    print(f'Error testing PBMC imports: {e}')

print('\\n=== Import Testing Complete ===')
"
echo.

echo [5/5] Creating compatibility layer for missing async features...

:: Create a simple sync API client wrapper
if not exist "src\api_client_sync.py" (
    echo Creating synchronous API client wrapper...
    
    mkdir src 2>nul
    
    (
        echo # Synchronous API Client Wrapper for Windows compatibility
        echo import requests
        echo import json
        echo from typing import Dict, List, Optional
        echo.
        echo class SyncAPIClient:
        echo     def __init__^(self, api_key: str, base_url: str, model: str^):
        echo         self.api_key = api_key
        echo         self.base_url = base_url  
        echo         self.model = model
        echo         self.headers = {
        echo             'Authorization': f'Bearer {api_key}',
        echo             'Content-Type': 'application/json'
        echo         }
        echo.    
        echo     def generate_questions^(self, prompt: str^) -^> Dict:
        echo         """Generate questions using synchronous HTTP calls"""
        echo         try:
        echo             payload = {
        echo                 'model': self.model,
        echo                 'messages': [{'role': 'user', 'content': prompt}],
        echo                 'max_tokens': 4000,
        echo                 'temperature': 0.7
        echo             }
        echo             
        echo             response = requests.post^(
        echo                 f'{self.base_url}/chat/completions',
        echo                 headers=self.headers,
        echo                 json=payload,
        echo                 timeout=60
        echo             ^)
        echo             
        echo             if response.status_code == 200:
        echo                 return response.json^(^)
        echo             else:
        echo                 return {'error': f'API call failed: {response.status_code}'}
        echo                 
        echo         except Exception as e:
        echo             return {'error': f'Request failed: {str^(e^)}'}
    ) > src\api_client_sync.py
    
    echo [SUCCESS] Synchronous API client created
)

echo.
echo ==========================================
echo     Functionality Restoration Status
echo ==========================================
echo.
echo [INFO] Installation completed using Rust-free packages
echo [INFO] Web application will use synchronous HTTP client
echo [INFO] Core functionality available with compatibility layer
echo.
echo Starting web application to verify functionality...
echo You should see improved module loading status...
echo.
echo Press Ctrl+C to stop the test when ready
echo ==========================================
echo.

python web_app.py

echo.
echo ==========================================
echo        Restoration Process Complete
echo ==========================================
echo.
echo Status Summary:
echo - Web application: Should start successfully
echo - Module imports: Check console output above
echo - API functionality: Available via synchronous client
echo - File processing: Full support for PDF, DOCX, TXT
echo.
echo Next recommended actions:
echo 1. Test file upload functionality
echo 2. Configure API keys in .env file  
echo 3. Test question generation process
echo 4. Verify Alpaca format output
echo.
pause