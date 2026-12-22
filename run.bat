@echo off
chcp 65001 >nul
title python-office 桌面版
cd /d "%~dp0"
python main.py
if errorlevel 1 pause
