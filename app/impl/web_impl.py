# -*- coding: utf-8 -*-
"""网页处理后端（1 项）：网页转电子书。"""
from __future__ import annotations

import os
import re
from pathlib import Path
from urllib.parse import urlparse

from ._helpers import find_cjk_font, ensure_dir, desktop_dir, out_dir


def _extract_text(html: str) -> str:
    """简单提取正文文本（去脚本/样式/标签）。"""
    html = re.sub(r"<script[\s\S]*?</script>", "", html, flags=re.I)
    html = re.sub(r"<style[\s\S]*?</style>", "", html, flags=re.I)
    html = re.sub(r"<(br|/p|/div|/h[1-6]|/li)[^>]*>", "\n", html, flags=re.I)
    html = re.sub(r"<[^>]+>", "", html)
    import html as htmllib
    text = htmllib.unescape(html)
    lines = [ln.strip() for ln in text.splitlines()]
    return "\n".join(ln for ln in lines if ln)


def url2ebook(url, tile, output_path=""):
    import requests
    output_path = out_dir(output_path)
    os.makedirs(output_path, exist_ok=True)
    try:
        resp = requests.get(url, timeout=30, headers={"User-Agent": "Mozilla/5.0"})
        resp.encoding = resp.apparent_encoding or "utf-8"
    except Exception as e:
        raise RuntimeError(f"抓取网页失败: {e}")
    text = _extract_text(resp.text)
    safe_title = "".join(c for c in tile if c not in '\\/:*?"<>|')[:40]
    txt_file = os.path.join(output_path, f"{safe_title}.txt")
    with open(txt_file, "w", encoding="utf-8") as f:
        f.write(f"{tile}\n来源: {url}\n\n{text}")

    # 生成 PDF
    pdf_file = os.path.join(output_path, f"{safe_title}.pdf")
    try:
        import fitz
        doc = fitz.open()
        page = doc.new_page()
        fontfile = find_cjk_font()
        fname = "cjk" if fontfile else "helv"
        if fontfile:
            page.insert_font(fontname=fname, fontfile=fontfile)
        x, y, fsize = 36, 40, 10
        for line in ([tile, ""] + text.splitlines()):
            page.insert_text((x, y), line[:90], fontname=fname, fontsize=fsize,
                             fontfile=fontfile or None)
            y += fsize + 5
            if y > page.rect.height - 40:
                page = doc.new_page()
                if fontfile:
                    page.insert_font(fontname=fname, fontfile=fontfile)
                y = 40
        doc.save(pdf_file)
        doc.close()
    except Exception as e:
        print(f"PDF 生成跳过: {e}")
        pdf_file = ""

    print(f"电子书已生成: {txt_file}" + (f" 和 {pdf_file}" if pdf_file else ""))
    return [txt_file, pdf_file] if pdf_file else [txt_file]
