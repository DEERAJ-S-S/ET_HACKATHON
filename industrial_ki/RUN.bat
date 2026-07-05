@echo off
echo.
echo ============================================
echo   Industrial Knowledge Intelligence
echo   PS8 - Unified Asset and Operations Brain
echo ============================================
echo.

cd /d "%~dp0"

REM Check Python 3.11
py -3.11 --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python 3.11 not found!
    echo.
    echo Download from:
    echo https://www.python.org/downloads/release/python-3119/
    echo.
    echo During install: CHECK "Add Python to PATH"
    pause
    exit /b 1
)
echo [OK] Python 3.11 found

REM Create venv if missing
if not exist "venv\" (
    echo [..] Creating virtual environment...
    py -3.11 -m venv venv
    echo [OK] Virtual environment created
) else (
    echo [OK] Virtual environment exists
)

REM Activate
call venv\Scripts\activate.bat
echo [OK] Virtual environment activated

REM Install packages
echo [..] Installing packages (3-5 minutes first time)...
pip install -r requirements.txt -q --disable-pip-version-check
echo [OK] Packages installed

REM Seed documents
echo [..] Ingesting sample documents...
cd backend
python seed_documents.py
cd ..

REM Start server
echo.
echo ============================================
echo   RUNNING AT: http://localhost:8000
echo   TEST API AT: http://localhost:8000/docs
echo   Press Ctrl+C to stop
echo ============================================
echo.
cd backend
uvicorn main:app --reload --host 0.0.0.0 --port 8000
