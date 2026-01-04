@echo off
REM G.O.A.T Quick Start Script for Windows

echo ==================================
echo G.O.A.T: Autonomous Research Agent
echo Quick Start Setup
echo ==================================

REM Check Python version
for /f "tokens=2" %%i in ('python --version 2^>^&1') do set python_version=%%i
echo ✓ Python version: %python_version%

REM Create virtual environment
echo.
echo Setting up virtual environment...
python -m venv venv
call venv\Scripts\activate.bat
echo ✓ Virtual environment created

REM Install dependencies
echo.
echo Installing dependencies...
pip install -q -r requirements.txt
echo ✓ Dependencies installed

REM Setup configuration
echo.
echo Setting up configuration...
if not exist .env (
    copy .env.example .env
    echo ✓ Created .env file (edit with your API key)
) else (
    echo ✓ .env file already exists
)

REM Create necessary directories
echo.
echo Creating directories...
if not exist logs mkdir logs
if not exist results mkdir results
if not exist cache mkdir cache
echo ✓ Directories created

REM Final instructions
echo.
echo ==================================
echo Setup Complete!
echo ==================================
echo.
echo Next steps:
echo 1. Edit .env and add your GOOGLE_API_KEY
echo 2. Launch the web UI:
echo    streamlit run app.py
echo.
echo Or run CLI:
echo    python main.py --query "Your question here"
echo.
echo For more help:
echo    python main.py --help
echo    type README.md
echo.
pause
