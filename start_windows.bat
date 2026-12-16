@echo off
chcp 65001 >nul
title VRC-MuteBox — VRChat OSC 气泡状态盒
echo 正在启动 VRC-MuteBox（已开启局域网模式，支持电脑与手机同步控制）...
python "%~dp0vrc_mutebox.py" --lan
if %ERRORLEVEL% NEQ 0 (
    echo.
    echo [错误] 未检测到 Python 3 环境，请先从 https://www.python.org 安装 Python 3.8+ 并勾选 Add to PATH。
    pause
)
