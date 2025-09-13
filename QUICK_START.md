# Quick Start Guide

## 🚀 One-Click Startup

### Windows Users
```cmd
Double-click start.bat
```

### Linux/Mac Users  
```bash
./start.sh
```

## 📋 Startup Menu Options

After launching, an interactive menu will appear:

```
🚀 Choose startup mode:
=============================================
[1] Web Interface (Recommended) - http://localhost:5000
[2] Command Line Mode - Process papers directory
[3] Full Pipeline - Generate questions + Alpaca format
[4] Demo Improvements - Show new features
[5] Configuration Validation
[0] Exit
=============================================
```

### Option Details

**[1] Web Interface** - Most user-friendly
- Visual file upload and preview
- Real-time processing progress
- Support 1-500 question quantity selection
- Multi-language configuration interface
- Online result file download

**[2] Command Line Mode** - For batch processing
- Auto-process all .txt files in papers/ directory
- Output to questions/ directory
- Detailed logging

**[3] Full Pipeline** - End-to-end processing
- Generate questions + Convert to Alpaca training format
- Output to TRANING_DATA/ directory
- Includes error reports and statistics

**[4] Demo Improvements** - View new features
- Showcase intelligent <think> content generation
- Demonstrate 1-500 question quantity control
- Verify system improvements

**[5] Configuration Validation** - Troubleshooting
- Check configuration file loading
- Verify API connections
- Run system self-check

## 🔧 Automated Features

The startup script automatically:
- ✅ **Check Python Environment** - Verify Python 3.8+ and pip
- ✅ **Create Virtual Environment** - Isolate project dependencies
- ✅ **Install Dependencies** - Auto-install requirements.txt and web_requirements.txt
- ✅ **Create Directory Structure** - papers/, questions/, logs/, web_temp/, etc.
- ✅ **Initialize Configuration** - Copy .env.example to .env
- ✅ **Error Handling** - Detailed error messages and solutions

## ⚙️ First-Time Setup

1. **Configure API Keys** (Required)
   ```bash
   # Edit .env file and add your API keys
   nano .env  # Linux/Mac
   notepad .env  # Windows
   ```

2. **Prepare Paper Files** (Optional)
   ```bash
   # Place .txt format papers in papers directory
   mkdir papers
   # Copy your paper files to papers/ directory
   ```

3. **Double-Click to Start**
   - Windows: Double-click `start.bat`
   - Linux/Mac: Double-click `start.sh` or run `./start.sh`

## 🎯 Recommended Usage

- **New Users**: Choose option [1] Web Interface for intuitive experience
- **Batch Processing**: Use option [2] Command Line Mode for efficiency
- **Production**: Use option [3] Full Pipeline for standardized output
- **Troubleshooting**: Use option [5] Configuration Validation for diagnostics

---
**System Requirements**: Windows 10+, Ubuntu 18.04+, macOS 10.14+  
**Python Requirements**: Python 3.8 or higher