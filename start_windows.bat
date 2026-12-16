@echo off
chcp 65001 >nul
title VRC-MuteBox — PC 桌面悬浮窗启动器

set "PYW_CMD="

:: 1. Prefer Windows Official Windowless Python 3 Launcher (pyw -3) so no black CMD box stays open!
where pyw >nul 2>&1
if %ERRORLEVEL% EQU 0 (
    py -3 -c "import sys, tkinter; sys.exit(0 if sys.version_info >= (3, 8) else 1)" >nul 2>&1
    if %ERRORLEVEL% EQU 0 set "PYW_CMD=pyw -3"
)

:: 2. Scan standard LocalAppData Python 3.8+ installations for pythonw.exe
if not defined PYW_CMD (
    for /d %%D in ("%LOCALAPPDATA%\Programs\Python\Python31*" "%LOCALAPPDATA%\Programs\Python\Python39*" "%LOCALAPPDATA%\Programs\Python\Python38*") do (
        if exist "%%D\pythonw.exe" set "PYW_CMD="%%D\pythonw.exe""
    )
)

:: 3. Fallback to pythonw / python on PATH
if not defined PYW_CMD (
    python -c "import sys, tkinter; sys.exit(0 if sys.version_info >= (3, 8) else 1)" >nul 2>&1
    if %ERRORLEVEL% EQU 0 set "PYW_CMD=pythonw"
)

if not defined PYW_CMD (
    echo [错误] 未找到包含 Tkinter 的 Python 3.8+ 环境。
    echo 请从 https://www.python.org 下载安装 Python 3.10+。
    pause
    exit /b 1
)

start "" %PYW_CMD% "%~dp0vrc_mutebox.py"
exit /b 0
