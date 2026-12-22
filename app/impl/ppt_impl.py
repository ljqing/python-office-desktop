# -*- coding: utf-8 -*-
"""PPT 处理后端（3 项），基于 python-pptx / COM。"""
from __future__ import annotations

import os
import sys
from pathlib import Path

from ._helpers import ensure_dir, out_path, desktop_dir, out_dir, ensure_suffix


def _win_ppt_convert(src, dst, fmt=32):
    try:
        import win32com.client as win32
    except ImportError:
        raise RuntimeError("需要 pywin32 且本机安装 Microsoft PowerPoint 才能转换")
    ppt = win32.Dispatch("PowerPoint.Application")
    ppt.Visible = True  # PowerPoint 需要可见
    try:
        pres = ppt.Presentations.Open(os.path.abspath(src))
        pres.SaveAs(os.path.abspath(dst), fmt)  # 32 = ppSaveAsPDF
        pres.Close()
    finally:
        ppt.Quit()


def ppt2pdf(path, output_path=""):
    outdir = out_dir(output_path)
    os.makedirs(outdir, exist_ok=True)
    out = ensure_suffix(os.path.join(outdir, Path(path).stem + ".pdf"), ".pdf")
    _win_ppt_convert(path, out, 32)
    print(f"已转换 -> {out}")
    return out


def ppt2img(input_path, output_path="", merge=False):
    """通过 COM 将 PPT 导出为图片。"""
    import win32com.client as win32
    output_path = out_dir(output_path)
    os.makedirs(output_path, exist_ok=True)
    ppt = win32.Dispatch("PowerPoint.Application")
    ppt.Visible = True
    results = []
    try:
        pres = ppt.Presentations.Open(os.path.abspath(input_path))
        for i, slide in enumerate(pres.Slides, 1):
            out = os.path.join(output_path, f"slide_{i:03d}.png")
            slide.Export(out, "PNG", 1920, 1080)
            results.append(out)
        pres.Close()
    finally:
        ppt.Quit()
    if merge and results:
        from PIL import Image
        imgs = [Image.open(p).convert("RGB") for p in results]
        w = max(i.width for i in imgs)
        h = sum(i.height for i in imgs)
        long = Image.new("RGB", (w, h), "white")
        y = 0
        for im in imgs:
            long.paste(im, (0, y)); y += im.height
        merged = os.path.join(output_path, "merged.png")
        long.save(merged)
        print(f"已合并为长图 -> {merged}")
        return merged
    print(f"已导出 {len(results)} 张图片")
    return results


def merge4ppt(input_path, output_path="", output_name="merge4ppt.pptx"):
    from pptx import Presentation
    outdir = out_dir(output_path)
    os.makedirs(outdir, exist_ok=True)
    files = sorted(Path(input_path).glob("*.pptx"))
    merged = Presentation()
    for f in files:
        src = Presentation(str(f))
        for slide in src.slides:
            blank = merged.slide_layouts[6]
            new_slide = merged.slides.add_slide(blank)
            for shape in slide.shapes:
                el = shape.element
                new_slide.shapes._spTree.insert_element_before(el, "p:extLst")
    out = os.path.join(outdir, ensure_suffix(str(output_name), ".pptx"))
    merged.save(out)
    print(f"已合并 {len(files)} 个 PPT -> {out}")
    return out
