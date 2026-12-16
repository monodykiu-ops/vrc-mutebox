@echo off
setlocal
cd /d "%~dp0"

REM 1. Prefer Windows Official Python Launcher (py -3 / pyw -3)
where pyw >nul 2>&1
if not errorlevel 1 (
    py -3 -c "import sys, tkinter; sys.exit(0 if sys.version_info >= (3, 8) else 1)" >nul 2>&1
    if not errorlevel 1 (
        start "" pyw -3 "%~dp0vrc_mutebox.py"
        exit /b 0
    )
)

REM 2. Scan standard LocalAppData Python 3.8+ installations
for /d %%D in ("%LOCALAPPDATA%\Programs\Python\Python31*" "%LOCALAPPDATA%\Programs\Python\Python39*" "%LOCALAPPDATA%\Programs\Python\Python38*") do (
    if exist "%%~D\pythonw.exe" (
        start "" "%%~D\pythonw.exe" "%~dp0vrc_mutebox.py"
        exit /b 0
    )
)

REM 3. Fallback to pythonw on PATH
where pythonw >nul 2>&1
if not errorlevel 1 (
    python -c "import sys, tkinter; sys.exit(0 if sys.version_info >= (3, 8) else 1)" >nul 2>&1
    if not errorlevel 1 (
        start "" pythonw "%~dp0vrc_mutebox.py"
        exit /b 0
    )
)

echo [ERROR] Python 3.8+ with Tkinter was not found on this PC.
echo Please install Python 3.10+ from https://www.python.org
pause
exit /b 1
