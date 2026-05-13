@echo off
title LeadHunter Pro — Setup
color 0B

echo.
echo  ========================================
echo    ⚡ LeadHunter Pro — Quick Setup
echo  ========================================
echo.

:: Check Python
python --version >nul 2>&1
if errorlevel 1 (
    echo  ❌ Python not found!
    echo     Please install Python 3.8+ from https://python.org
    echo     Make sure to check "Add Python to PATH"
    pause
    exit /b 1
)

echo  ✓ Python found
echo.

:: Create virtual environment
echo  Creating virtual environment...
python -m venv venv
call venv\Scripts\activate

:: Upgrade pip
echo  Upgrading pip...
python -m pip install --upgrade pip --quiet

:: Install dependencies
echo  Installing dependencies...
pip install -r requirements.txt --quiet

:: Install Playwright
echo  Installing Playwright...
pip install playwright --quiet
playwright install chromium

echo.
echo  ========================================
echo    ✅ Setup Complete!
echo  ========================================
echo.
echo  To run LeadHunter Pro:
echo    python main.py
echo.
pause
