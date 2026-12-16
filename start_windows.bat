@echo off
chcp 65001 >nul
title VRC-MuteBox — VRChat OSC 气泡状态盒

set "PY_CMD="

:: 1. Prefer Windows Official Python 3 Launcher (py -3) with Python >= 3.8
where py >nul 2>&1
if %ERRORLEVEL% EQU 0 (
    py -3 -c "import sys; sys.exit(0 if sys.version_info >= (3, 8) else 1)" >nul 2>&1
    if %ERRORLEVEL% EQU 0 set "PY_CMD=py -3"
)

:: 2. Scan standard LocalAppData Python 3.8+ installations (handles older Anaconda on PATH)
if not defined PY_CMD (
    for /d %%D in ("%LOCALAPPDATA%\Programs\Python\Python31*" "%LOCALAPPDATA%\Programs\Python\Python39*" "%LOCALAPPDATA%\Programs\Python\Python38*") do (
        if exist "%%D\python.exe" set "PY_CMD="%%D\python.exe""
    )
)

:: 3. Fallback to python on PATH
if not defined PY_CMD (
    python -c "import sys; sys.exit(0 if sys.version_info >= (3, 8) else 1)" >nul 2>&1
    if %ERRORLEVEL% EQU 0 set "PY_CMD=python"
)

if not defined PY_CMD (
    echo [错误] 未找到 Python 3.8 及以上版本（当前 PATH 中的 Python 版本过旧或未安装）。
    echo 请从 https://www.python.org 下载安装 Python 3.10+。
    pause
    exit /b 1
)

echo 正在使用 %PY_CMD% 启动 VRC-MuteBox（已开启电脑端 + 手机局域网无线端）...
%PY_CMD% "%~dp0vrc_mutebox.py" --lan
if %ERRORLEVEL% NEQ 0 (
    echo.
    echo [异常退出] 程序运行出错，请检查上方报错信息。
    pause
)
