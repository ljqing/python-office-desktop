# -*- coding: utf-8 -*-
"""后端通用工具：桌面路径、输出路径规范化、字体查找。"""
from __future__ import annotations

import os
import sys
from pathlib import Path


def desktop_dir() -> str:
    """获取用户桌面目录（跨平台，兼容 Windows OneDrive 桌面重定向）。"""
    if sys.platform == "win32":
        try:
            import ctypes
            buf = ctypes.create_unicode_buffer(1024)
            # CSIDL_DESKTOPDIRECTORY = 0x10
            if ctypes.windll.shell32.SHGetFolderPathW(None, 0x10, None, 0, buf) == 0 and buf.value:
                return buf.value
        except Exception:
            pass
    d = Path.home() / "Desktop"
    if d.exists():
        return str(d)
    return str(Path.home())


def _is_blank_dir(candidate) -> bool:
    s = str(candidate or "").strip()
    return s in ("", ".", "./", ".\\")


def ensure_suffix(path: str, suffix: str) -> str:
    """确保路径带有后缀；suffix 为 '.pdf' 时仅补齐缺失后缀，为 '_watermark.pdf' 时按文件名尾缀补齐。"""
    if not suffix:
        return str(path)
    p = Path(path)
    if suffix.startswith("."):
        if p.suffix:
            return str(path)
        return str(p.with_name(p.name + suffix))
    if p.name.lower().endswith(suffix.lower()):
        return str(path)
    return str(p.with_name(p.name + suffix))


def out_dir(candidate: str = "") -> str:
    """解析输出目录：留空或 './' 时返回桌面目录。"""
    s = str(candidate or "").strip()
    if _is_blank_dir(s):
        return desktop_dir()
    p = Path(s)
    if p.is_dir() or s.endswith(("/", "\\")):
        return str(p)
    # 若传入的是文件路径，取其父目录
    if p.suffix:
        return str(p.parent) or desktop_dir()
    return str(p)


def out_file(candidate: str = "", default_name: str = "output", suffix: str = "") -> str:
    """解析输出文件路径：留空 → 桌面/default_name；目录 → 目录/default_name；始终补后缀。"""
    s = str(candidate or "").strip()
    if _is_blank_dir(s):
        p = Path(desktop_dir()) / default_name
    else:
        p = Path(s)
        if p.is_dir() or s.endswith(("/", "\\")):
            p = p / default_name
    if suffix:
        p = Path(ensure_suffix(str(p), suffix))
    return str(p)


def out_path(input_file: str, candidate: str = "", default_suffix: str = "") -> str:
    """根据输入文件与候选输出，返回最终输出路径（默认在桌面，并保证后缀）。"""
    stem = Path(input_file).stem if input_file else "output"
    s = str(candidate or "").strip()
    if _is_blank_dir(s):
        p = Path(desktop_dir()) / f"{stem}{default_suffix}"
    else:
        p = Path(s)
        if p.is_dir() or s.endswith(("/", "\\")):
            p = p / f"{stem}{default_suffix}"
    if default_suffix:
        p = Path(ensure_suffix(str(p), default_suffix))
    return str(p)


def ensure_dir(path: str):
    d = path if os.path.isdir(path) else os.path.dirname(path)
    if d:
        os.makedirs(d, exist_ok=True)


def find_cjk_font() -> str:
    """查找可用的中文字体文件。"""
    candidates = [
        r"C:\Windows\Fonts\msyh.ttc",
        r"C:\Windows\Fonts\simhei.ttf",
        r"C:\Windows\Fonts\simsun.ttc",
        r"C:\Windows\Fonts\msyhbd.ttc",
        "/System/Library/Fonts/PingFang.ttc",
        "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    ]
    for c in candidates:
        if os.path.exists(c):
            return c
    return ""


def human_size(n: int) -> str:
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024:
            return f"{n:.1f} {unit}"
        n /= 1024
    return f"{n:.1f} TB"


def is_modern_pymupdf() -> bool:
    try:
        import fitz
        return hasattr(fitz, "open")
    except Exception:
        return False
