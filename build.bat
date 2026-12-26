@echo off
rem Builds dist\WorkflowEngine\WorkflowEngine.exe. Double-click it, or name a Python:
rem     build.bat C:\path\to\python.exe
rem Set NO_PAUSE=1 to skip the "press any key" at the end.
setlocal
cd /d "%~dp0"
set "PY="
set "NOPKG="

if "%~1"=="" goto search
call :check "%~1"
if defined PY goto build
if defined NOPKG goto no_pyinstaller
echo ERROR: This Python does not run:
echo   "%~1"
goto failed

:search
rem First the python command, then a WinPython in this folder or up to four folders above.
echo Looking for a Python with PyInstaller...
call :check python
for %%D in ("." ".." "..\.." "..\..\.." "..\..\..\..") do if not defined PY call :look "%%~fD"
if defined PY goto build
if defined NOPKG goto no_pyinstaller

echo ERROR: Python was not found.
echo Put the WinPython folder next to this one, or name a Python:
echo   build.bat C:\path\to\python.exe
goto failed

:no_pyinstaller
echo ERROR: Python was found, but PyInstaller is not installed in it.
echo Install it with this command, then run build.bat again:
echo   "%NOPKG%" -m pip install pyinstaller
goto failed

:build
echo Building with "%PY%"
echo.
"%PY%" -m PyInstaller --noconfirm --clean --noconsole --onedir --name WorkflowEngine ^
    --icon "configs/icon.ico" ^
    --add-data "configs/icon.png;internal" ^
    --add-data "configs/app_icon.png;internal" ^
    main.py
if errorlevel 1 goto build_failed

rem These stay outside the .exe so that they can be edited on the office PC.
rem configs\global_config.json is left out because it holds a path from this PC.
set "OUT=dist\WorkflowEngine"
xcopy tasks "%OUT%\tasks\" /E /I /Y >nul || goto copy_failed
xcopy samples\input "%OUT%\samples\input\" /E /I /Y >nul || goto copy_failed
if not exist "%OUT%\configs" mkdir "%OUT%\configs"
copy /Y configs\config.json "%OUT%\configs\" >nul || goto copy_failed
copy /Y configs\global_config.default.json "%OUT%\configs\" >nul || goto copy_failed

echo.
echo Done: "%~dp0%OUT%\WorkflowEngine.exe"
if not defined NO_PAUSE pause
exit /b 0

:build_failed
echo.
echo ERROR: PyInstaller stopped. The reason is in the messages above.
goto failed

:copy_failed
echo.
echo ERROR: The app was built, but its tasks, samples or configs could not be copied.
goto failed

:failed
echo.
if not defined NO_PAUSE pause
exit /b 1

rem Checks each WinPython in a folder, unpacked directly or inside its download folder.
:look
for /d %%W in ("%~1\WPy*") do if not defined PY call :check "%%~fW\python\python.exe"
for /d %%F in ("%~1\Winpython*") do for /d %%W in ("%%~fF\WPy*") do if not defined PY call :check "%%~fW\python\python.exe"
exit /b 0

rem Sets PY if this Python can build, or NOPKG if it only lacks PyInstaller.
:check
"%~1" -c "import sys" >nul 2>&1 || exit /b 0
"%~1" -c "import PyInstaller" >nul 2>&1 || goto lacks
set "PY=%~1"
exit /b 0
:lacks
if not defined NOPKG set "NOPKG=%~1"
exit /b 0
