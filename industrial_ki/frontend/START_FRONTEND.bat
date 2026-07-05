@echo off
echo.
echo ============================================
echo   Industrial KI - Frontend Setup
echo ============================================
echo.

cd /d "%~dp0"

REM Check Node.js
node --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Node.js not found!
    echo.
    echo Download from: https://nodejs.org
    echo Choose the LTS version and install it.
    pause
    exit /b 1
)
echo [OK] Node.js found

REM Install packages
echo [..] Installing React packages (2-3 minutes first time)...
npm install
if errorlevel 1 (
    echo ERROR during npm install.
    pause
    exit /b 1
)
echo [OK] Packages installed

REM Start React app
echo.
echo ============================================
echo   Frontend running at: http://localhost:3000
echo   Make sure backend is ALSO running on 8000
echo   Press Ctrl+C to stop
echo ============================================
echo.
npm start
