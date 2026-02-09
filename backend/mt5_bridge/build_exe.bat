@echo off
REM XAU Bot MT5 Bridge - Build Executable
REM ======================================
REM Run this on Windows to create the standalone .exe

echo ========================================
echo Building XAU Bot MT5 Bridge Installer
echo ========================================

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python not found. Please install Python 3.10+
    pause
    exit /b 1
)

REM Install requirements
echo Installing dependencies...
pip install -r requirements.txt
if errorlevel 1 (
    echo ERROR: Failed to install dependencies
    pause
    exit /b 1
)

REM Build with PyInstaller
echo Building executable...
pyinstaller --onefile --windowed --name "XAUBot_Bridge" --icon=icon.ico mt5_bridge_app.py
if errorlevel 1 (
    echo ERROR: Build failed
    pause
    exit /b 1
)

echo ========================================
echo BUILD SUCCESSFUL!
echo Executable: dist\XAUBot_Bridge.exe
echo ========================================
pause
