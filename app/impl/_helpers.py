# -*- coding: utf-8 -*-
"""后端通用工具：路径解析、字体查找、输出规范化。"""

from __future__ import annotations

import os
import sys
from pathlib import Path


def out_path(input_file: str, candidate: str = "", default_suffix: str = "") -> str:
    """根据输入文件与候选输出，返回最终输出路径。"""
    if candidate and candidate not in ("./", ".", ""):
        p = Path(candidate)
        # 候选是目录 -> 拼上输入文件名
        if p.is_dir() or str(candidate).endswith(("/", "\\")):
            stem = Path(input_file).stem
            return str(p / f"{stem}{default_suffix}")
        return str(p)
    stem = Path(input_file).stem
    return str(Path(input_file).parent / f"{stem}{default_suffix}")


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
