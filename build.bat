@echo off
setlocal
cd /d "%~dp0"
set "PY=python"
if not "%~1"=="" set "PY=%~1"

"%PY%" -c "import PyInstaller" >nul 2>&1
if errorlevel 1 (
    echo PyInstaller is missing. Install it first:  "%PY%" -m pip install pyinstaller
    exit /b 1
)

"%PY%" -m PyInstaller --noconfirm --clean --noconsole --onedir --name WorkflowEngine ^
    --icon "configs/icon.ico" ^
    --add-data "configs/icon.png;internal" ^
    --add-data "configs/app_icon.png;internal" ^
    main.py
if errorlevel 1 exit /b 1

rem These stay outside the .exe so that they can be edited on the office PC.
rem configs\global_config.json is left out because it holds a path from this PC.
set "OUT=dist\WorkflowEngine"
xcopy tasks "%OUT%\tasks\" /E /I /Y >nul
xcopy samples\input "%OUT%\samples\input\" /E /I /Y >nul
if not exist "%OUT%\configs" mkdir "%OUT%\configs"
copy /Y configs\config.json "%OUT%\configs\" >nul
copy /Y configs\global_config.default.json "%OUT%\configs\" >nul

echo.
echo Done: %~dp0%OUT%\WorkflowEngine.exe
