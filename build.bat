@echo off
chcp 65001 >nul
title python-office 桌面版 - 一键打包
echo ============================================
echo   python-office 桌面版 - 一键打包为 exe
echo ============================================
echo.

cd /d "%~dp0"

echo [1/3] 检查依赖...
python -c "import PySide6, PyInstaller" 2>nul
if errorlevel 1 (
    echo 正在安装依赖，请稍候...
    python -m pip install -r requirements.txt
)

echo.
echo [2/3] 处理旧构建（备份而非删除，避免误删）...
if exist build rmdir /s /q build
if exist dist\python-office-desktop (
    if exist dist\_old_python-office-desktop rmdir /s /q dist\_old_python-office-desktop
    rename dist\python-office-desktop _old_python-office-desktop
)

echo.
echo [3/3] 开始打包（可能需要几分钟）...
python -m PyInstaller build.spec --noconfirm

echo.
if exist "dist\python-office-desktop\python-office-desktop.exe" (
    echo ============================================
    echo   打包完成！
    echo   可执行文件: dist\python-office-desktop\python-office-desktop.exe
    echo ============================================
) else (
    echo 打包失败，请查看上方错误信息。
)
pause
