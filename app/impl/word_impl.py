# -*- coding: utf-8 -*-
"""Word 文档处理后端（5 项），基于 python-docx。"""
from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path

from docx import Document
from docx.oxml.ns import qn

from ._helpers import ensure_dir, out_path, desktop_dir, out_dir, ensure_suffix


def _office_available() -> bool:
    return sys.platform == "win32"


def _win_word_convert(src, dst, save_format):
    """通过 COM 调用本机 Word 转换格式。"""
    try:
        import win32com.client as win32
    except ImportError:
        raise RuntimeError("需要安装 pywin32 且本机装有 Microsoft Word 才能转换格式")
    word = win32.Dispatch("Word.Application")
    word.Visible = False
    try:
        doc = word.Documents.Open(os.path.abspath(src))
        doc.SaveAs(os.path.abspath(dst), FileFormat=save_format)
        doc.Close(False)
    finally:
        word.Quit()


def docx2pdf(path, output_path=""):
    # 目录批量
    if os.path.isdir(path):
        files = list(Path(path).glob("*.docx"))
        outdir = out_dir(output_path)
        os.makedirs(outdir, exist_ok=True)
        results = []
        for f in files:
            out = os.path.join(outdir, f.stem + ".pdf")
            _win_word_convert(str(f), out, 17)  # wdFormatPDF
            results.append(out)
        print(f"已批量转换 {len(results)} 个 DOCX -> PDF")
        return results
    out = out_path(path, output_path, ".pdf")
    ensure_dir(out)
    _win_word_convert(path, out, 17)
    print(f"已转换 -> {out}")
    return out


def merge4docx(input_path, output_path="", new_word_name="merge4docx.docx"):
    outdir = out_dir(output_path)
    os.makedirs(outdir, exist_ok=True)
    files = sorted(Path(input_path).glob("*.docx"))
    merged = Document()
    for i, f in enumerate(files):
        doc = Document(str(f))
        if i:
            merged.add_page_break()
        for element in doc.element.body.iterchildren():
            if element.tag in (qn("w:p"), qn("w:tbl")):
                merged.element.body.append(element)
    name = new_word_name if str(new_word_name).lower().endswith(".docx") else str(new_word_name) + ".docx"
    out = os.path.join(outdir, name)
    merged.save(out)
    print(f"已合并 {len(files)} 个 DOCX -> {out}")
    return out


def _resolve_convert_out(input_path, output_path, output_name, suffix):
    s = str(output_path or "").strip()
    if not s or s in (".", "./", ".\\"):
        return ensure_suffix(os.path.join(desktop_dir(), output_name or (Path(input_path).stem + suffix)), suffix)
    if os.path.isdir(s) or s.endswith(("/", "\\")):
        os.makedirs(s, exist_ok=True)
        name = output_name or (Path(input_path).stem + suffix)
        return ensure_suffix(os.path.join(s, name), suffix)
    return ensure_suffix(s, suffix)


def doc2docx(input_path, output_path="", output_name=""):
    out = _resolve_convert_out(input_path, output_path, output_name, ".docx")
    ensure_dir(out)
    _win_word_convert(input_path, out, 16)  # wdFormatDocumentDefault = docx
    print(f"已转换 -> {out}")
    return out


def docx2doc(input_path, output_path="", output_name=""):
    out = _resolve_convert_out(input_path, output_path, output_name, ".doc")
    ensure_dir(out)
    _win_word_convert(input_path, out, 0)  # wdFormatDocument = doc
    print(f"已转换 -> {out}")
    return out


def docx4imgs(word_path, img_path=""):
    import zipfile
    s = str(img_path or "").strip()
    if s and s not in (".", "./", ".\\"):
        outdir = out_dir(s)
    else:
        outdir = str(Path(desktop_dir()) / f"{Path(word_path).stem}_imgs")
    os.makedirs(outdir, exist_ok=True)
    results = []
    with zipfile.ZipFile(word_path) as z:
        for name in z.namelist():
            if name.startswith("word/media/"):
                data = z.read(name)
                out = os.path.join(outdir, os.path.basename(name))
                with open(out, "wb") as f:
                    f.write(data)
                results.append(out)
    print(f"已提取 {len(results)} 张图片 -> {outdir}")
    return results
