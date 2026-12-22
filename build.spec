# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller 打包配置：把应用打包成单目录桌面程序。"""
from PyInstaller.utils.hooks import collect_submodules

block_cipher = None

# 需要隐式导入的模块（后端动态 importlib.import_module）
import importlib.util

hiddenimports = []
hiddenimports += collect_submodules("app.impl")
hiddenimports += [
    "app", "app.core", "app.core.schema", "app.core.registry", "app.core.engine", "app.core.unit_test",
    "app.ui", "app.ui.main_window", "app.ui.form_widget", "app.ui.worker", "app.ui.theme", "app.ui.test_dialog",
    "fitz", "openpyxl", "docx", "PIL", "qrcode", "wordcloud", "jieba", "faker", "requests",
    "numpy",
]
# 可选依赖：仅当环境中存在时才打包，避免缺失模块导致构建警告/失败
for _opt in ("pyttsx3", "cv2", "win32com", "win32com.client", "PyOfficeRobot"):
    try:
        if importlib.util.find_spec(_opt) is not None:
            hiddenimports.append(_opt)
    except (ImportError, ValueError):
        pass

a = Analysis(
    ["main.py"],
    pathex=[],
    binaries=[],
    datas=[
        ("app", "app"),
        ("assets/icon.png", "assets"),
    ],
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["tkinter", "matplotlib", "scipy"],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="python-office-desktop",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon="assets/icon.ico",
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name="python-office-desktop",
)
