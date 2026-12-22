# -*- coding: utf-8 -*-
"""PDF 处理后端（13 项），基于 PyMuPDF。"""
from __future__ import annotations

import os
from pathlib import Path

try:
    import pymupdf as fitz  # PyMuPDF 2.x
except ImportError:
    import fitz  # PyMuPDF 1.x

from ._helpers import out_path, ensure_dir, find_cjk_font, desktop_dir, ensure_suffix


def _new_doc_from(input_file):
    return fitz.open(input_file)


def _set_run_font(run, size, bold=False, italic=False, color=0):
    """设置 run 的字号、粗斜体、颜色与中英文字体。"""
    from docx.shared import Pt, RGBColor
    from docx.oxml.ns import qn

    run.font.size = Pt(max(4.0, min(72.0, float(size))))
    run.bold = bool(bold)
    run.italic = bool(italic)
    if color:
        run.font.color.rgb = RGBColor((color >> 16) & 0xFF,
                                      (color >> 8) & 0xFF, color & 0xFF)
    run.font.name = "Microsoft YaHei"
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        from docx.oxml import OxmlElement
        rfonts = OxmlElement("w:rFonts")
        rpr.insert(0, rfonts)
    rfonts.set(qn("w:ascii"), "Microsoft YaHei")
    rfonts.set(qn("w:hAnsi"), "Microsoft YaHei")
    rfonts.set(qn("w:eastAsia"), "Microsoft YaHei")


def _add_table(doc, rows):
    """把二维文本表写入 Word。"""
    if not rows:
        return
    nrows = len(rows)
    ncols = max(len(r) for r in rows)
    if nrows < 2 or ncols < 2:
        return
    tbl = doc.add_table(rows=nrows, cols=ncols)
    tbl.style = "Table Grid"
    tbl.autofit = True
    for ri, row in enumerate(rows):
        for ci in range(ncols):
            val = (row[ci] if ci < len(row) else "") or ""
            cell = tbl.cell(ri, ci)
            cell.text = val.replace("\n", " ").strip()
            for p in cell.paragraphs:
                p.paragraph_format.space_before = 0
                p.paragraph_format.space_after = 0
                for run in p.runs:
                    _set_run_font(run, 9, bold=(ri == 0))


def _add_image(doc, image_bytes, rect, page_width):
    """按 PDF 中的原始尺寸插入图片。"""
    from io import BytesIO
    from docx.shared import Pt
    from docx.enum.text import WD_ALIGN_PARAGRAPH

    avail = max(80.0, page_width - 72.0)
    w = min(max(20.0, rect.width), avail)
    h = rect.height * (w / rect.width) if rect.width else rect.height
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(4)
    try:
        p.add_run().add_picture(BytesIO(image_bytes), width=Pt(w), height=Pt(h))
    except Exception:
        p.add_run().add_picture(BytesIO(image_bytes), width=Pt(w))


def _page_items(page, pdf, tables):
    """提取单页的文本块 / 表格 / 图片元素，按视觉位置排序。"""
    items = []
    table_rects = []

    for rect, rows in tables:
        if rect.get_area() > 0:
            table_rects.append(rect)
        items.append((rect.y0, rect.x0, "table", rows))

    data = page.get_text("dict")
    for block in data.get("blocks", []):
        if block.get("type") != 0:
            continue
        bbox = fitz.Rect(block["bbox"])
        if bbox.get_area() <= 0:
            continue
        # 与表格区域大部分重叠的文本由表格负责
        if any((bbox & tr).get_area() > 0.55 * bbox.get_area() for tr in table_rects):
            continue
        lines = []
        for line in block.get("lines", []):
            spans = [s for s in line.get("spans", []) if s.get("text")]
            if not spans:
                continue
            lrect = fitz.Rect(line["bbox"])
            lines.append((lrect, spans))
        if lines:
            items.append((bbox.y0, bbox.x0, "text", lines))

    # 图片：按 xref 去重，提取全部出现位置
    seen_xref = set()
    for info in page.get_images(full=True):
        xref = info[0]
        if xref in seen_xref:
            continue
        seen_xref.add(xref)
        try:
            extracted = pdf.extract_image(xref)
            image_bytes = extracted["image"]
        except Exception:
            continue
        for rect in page.get_image_rects(xref):
            if rect.width < 8 or rect.height < 8:
                continue
            items.append((rect.y0, rect.x0, "image", (image_bytes, rect)))

    # 按垂直位置分组（容差 6pt），同行按水平位置排序
    items.sort(key=lambda it: (round(it[0] / 6.0), it[1]))
    return items


def _add_text_block(doc, lines, page_width):
    """把若干视觉行还原为段落，保留字号 / 加粗 / 颜色 / 对齐。"""
    from docx.shared import Pt
    from docx.enum.text import WD_ALIGN_PARAGRAPH

    # 按行间距拆段
    groups = []
    cur = []
    prev_y1 = None
    for lrect, spans in lines:
        if cur and prev_y1 is not None and (lrect.y0 - prev_y1) > max(10.0, (lrect.height or 12) * 0.85):
            groups.append(cur)
            cur = []
        cur.append((lrect, spans))
        prev_y1 = lrect.y1
    if cur:
        groups.append(cur)

    content_left, content_right = 36.0, page_width - 36.0
    content_width = max(1.0, content_right - content_left)
    para_count = 0

    for group in groups:
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(4)
        # 推断对齐方式
        centers = [(r.x0 + r.x1) / 2 for r, _ in group]
        widths = [r.width for r, _ in group]
        avg_center = sum(centers) / len(centers)
        if (abs(avg_center - page_width / 2) < 24 and
                sum(widths) / len(widths) < content_width * 0.78):
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        elif (min(r.x1 for r, _ in group) > content_right - 40 and
              max(r.x0 for r, _ in group) > content_left + content_width * 0.35):
            p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        else:
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT

        for li, (lrect, spans) in enumerate(group):
            # 行间衔接：英文加空格，中文直接连
            if li > 0:
                prev_text = "".join(s["text"] for s in group[li - 1][1])
                if prev_text and not prev_text[-1].isspace() and not prev_text[-1].isascii():
                    pass
                else:
                    p.add_run(" ")
            for s in spans:
                text = s["text"].replace("\x00", "")
                if not text:
                    continue
                run = p.add_run(text)
                flags = int(s.get("flags", 0))
                _set_run_font(run, s.get("size", 11),
                              bold=bool(flags & 16),
                              italic=bool(flags & 2),
                              color=int(s.get("color", 0)))
        if p.text.strip():
            para_count += 1
        else:
            p._element.getparent().remove(p._element)
    return para_count


def pdf2docx(input_file, output_file="", password="", mode="smart"):
    """PDF 转 DOCX：保留页面尺寸、文字样式、表格与图片。

    mode: smart=智能（扫描件自动转图片页）, text=文本保真, image=整页图片
    """
    from docx import Document
    from docx.shared import Pt
    from io import BytesIO

    out = out_path(input_file, output_file, ".docx")
    if not out.lower().endswith(".docx"):
        out += ".docx"
    ensure_dir(out)

    pdf = fitz.open(input_file)
    if pdf.needs_pass:
        if not password or not pdf.authenticate(password):
            pdf.close()
            raise RuntimeError("PDF 已加密，请在「打开密码」中填写密码后重试。")

    mode = (mode or "smart").lower()
    total_chars = sum(len(page.get_text("text").strip()) for page in pdf)
    # 扫描件判定：几乎无文字，且页面被大图覆盖
    image_cover = 0.0
    for page in pdf:
        area = page.rect.get_area() or 1.0
        try:
            img_area = sum(rect.get_area()
                           for info in page.get_images(full=True)
                           for rect in page.get_image_rects(info[0]))
        except Exception:
            img_area = 0.0
        image_cover += min(1.0, img_area / area)
    avg_cover = image_cover / max(1, pdf.page_count)
    scan_detected = (total_chars / max(1, pdf.page_count) < 3
                     and avg_cover > 0.25)
    if scan_detected and mode == "smart":
        mode = "image"

    doc = Document()
    normal = doc.styles["Normal"]
    normal.font.name = "Microsoft YaHei"
    normal.font.size = Pt(11)

    para_total = 0
    table_total = 0
    image_total = 0
    page_count = pdf.page_count

    for pno, page in enumerate(pdf):
        rect = page.rect
        rotation = page.rotation if hasattr(page, "rotation") else 0
        if rotation in (90, 270):
            pw, ph = rect.height, rect.width
        else:
            pw, ph = rect.width, rect.height
        sec = doc.sections[0] if pno == 0 else doc.add_section()
        sec.page_width = Pt(pw)
        sec.page_height = Pt(ph)
        sec.top_margin = Pt(36)
        sec.bottom_margin = Pt(36)
        sec.left_margin = Pt(36)
        sec.right_margin = Pt(36)

        if mode == "image":
            pix = page.get_pixmap(matrix=fitz.Matrix(1.6, 1.6), alpha=False)
            p = doc.add_paragraph()
            p.add_run().add_picture(BytesIO(pix.tobytes("png")), width=Pt(pw - 72))
            image_total += 1
            continue

        tables = []
        if mode == "smart":
            try:
                for t in page.find_tables().tables:
                    rows = t.extract()
                    if rows and len(rows) >= 2 and max(len(r) for r in rows) >= 2:
                        tables.append((fitz.Rect(t.bbox), rows))
            except Exception:
                pass

        items = _page_items(page, pdf, tables)
        for _y, _x, kind, payload in items:
            if kind == "text":
                para_total += _add_text_block(doc, payload, pw)
            elif kind == "table":
                _add_table(doc, payload)
                table_total += 1
            elif kind == "image":
                image_bytes, img_rect = payload
                _add_image(doc, image_bytes, img_rect, pw)
                image_total += 1

    was_empty = para_total == 0 and table_total == 0 and image_total == 0
    pdf.close()
    if was_empty:
        raise RuntimeError("PDF 中未提取到任何文本、表格或图片，无法转换；若为扫描件请改用「图片模式」或先进行 OCR。")

    doc.save(out)
    if scan_detected and mode == "image":
        print(f"检测到扫描件（无可提取文字），已自动按整页图片模式转换 {page_count} 页。")
        print("提示：图片模式不可编辑，如需可编辑文字请先用 OCR 功能识别。")
    print(f"转换完成：{para_total} 段 / {table_total} 表 / {image_total} 图 -> {out}")
    return out


def pdf2imgs(input_file, output_file="", merge=False):
    base = out_path(input_file, output_file, "")
    if merge:
        out = base if base.lower().endswith((".png", ".jpg")) else base + "_merged.png"
        ensure_dir(out)
        pdf = fitz.open(input_file)
        pix_list = [p.get_pixmap(matrix=fitz.Matrix(1.5, 1.5)) for p in pdf]
        pdf.close()
        from PIL import Image
        imgs = [Image.frombytes("RGB", (p.width, p.height), p.samples) for p in pix_list]
        w = max(i.width for i in imgs)
        h = sum(i.height for i in imgs)
        long = Image.new("RGB", (w, h), "white")
        y = 0
        for im in imgs:
            long.paste(im, (0, y))
            y += im.height
        long.save(out)
        print(f"已合并 {len(imgs)} 页为长图 -> {out}")
        return out
    else:
        s = str(output_file or "").strip()
        if s and s not in (".", "./", ".\\"):
            p = Path(s)
            if p.is_dir() or s.endswith(("/", "\\")):
                outdir = str(p)
            elif p.suffix.lower() in (".png", ".jpg", ".jpeg"):
                base_dir = p.parent if str(p.parent) else Path(desktop_dir())
                outdir = str(base_dir / f"{Path(input_file).stem}_imgs")
            else:
                outdir = str(p)
        else:
            outdir = str(Path(desktop_dir()) / f"{Path(input_file).stem}_imgs")
        os.makedirs(outdir, exist_ok=True)
        pdf = fitz.open(input_file)
        results = []
        for i, page in enumerate(pdf):
            pix = page.get_pixmap(matrix=fitz.Matrix(1.5, 1.5))
            p = os.path.join(outdir, f"page_{i+1:03d}.png")
            pix.save(p)
            results.append(p)
        pdf.close()
        print(f"已导出 {len(results)} 张图片 -> {outdir}")
        return results


def txt2pdf(input_file, output_file=""):
    out = out_path(input_file, output_file, ".pdf")
    if not out.lower().endswith(".pdf"):
        out += ".pdf"
    ensure_dir(out)
    with open(input_file, "r", encoding="utf-8", errors="ignore") as f:
        text = f.read()
    doc = fitz.open()
    fontname = "china-s"  # PyMuPDF 内置简体中文字体，文本可检索/可提取
    page = doc.new_page()
    x, y = 36, 40
    fsize = 11
    line_h = fsize + 6
    max_width = page.rect.width - 72

    def wrap(s):
        """按字符宽度精确折行，兼容中英文混排。"""
        result = []
        cur = ""
        for ch in s:
            trial = cur + ch
            if cur and fitz.get_text_length(trial, fontname=fontname, fontsize=fsize) > max_width:
                result.append(cur)
                cur = ch
            else:
                cur = trial
        result.append(cur)
        return result

    for raw in text.splitlines():
        for seg in (wrap(raw) if raw.strip() else [""]):
            if y > page.rect.height - 40:
                page = doc.new_page()
                y = 40
            if seg:
                page.insert_text((x, y), seg, fontname=fontname, fontsize=fsize)
            y += line_h
    doc.save(out)
    doc.close()
    print(f"文本已转为 PDF -> {out}")
    return out


def split4pdf(input_file, output_file="", from_page=-1, to_page=-1):
    out = out_path(input_file, output_file, ".pdf")
    ensure_dir(out)
    pdf = fitz.open(input_file)
    n = pdf.page_count
    start = from_page if 0 <= from_page < n else 0
    end = to_page if 0 <= to_page < n else n - 1
    if end < start:
        start, end = end, start
    new = fitz.open()
    new.insert_pdf(pdf, from_page=start, to_page=end)
    new.save(out)
    new.close(); pdf.close()
    print(f"已拆分第 {start}-{end} 页 -> {out}")
    return out


def merge2pdf(input_file_list, output_file=""):
    s = str(output_file or "").strip()
    if not s or s in (".", "./", ".\\"):
        out = str(Path(desktop_dir()) / "merged.pdf")
    else:
        p = Path(s)
        if p.is_dir() or s.endswith(("/", "\\")):
            out = str(p / "merged.pdf")
        else:
            out = str(p)
    out = ensure_suffix(out, ".pdf")
    ensure_dir(out)
    merged = fitz.open()
    for f in input_file_list:
        with fitz.open(f) as doc:
            merged.insert_pdf(doc)
    merged.save(out)
    merged.close()
    print(f"已合并 {len(input_file_list)} 个 PDF -> {out}")
    return out


def del4pdf(input_file, page_nums, output_file=""):
    out = out_path(input_file, output_file, ".pdf")
    ensure_dir(out)
    pages = [int(x) for x in str(page_nums).replace("，", ",").split(",") if x.strip()]
    pdf = fitz.open(input_file)
    for p in sorted(set(pages), reverse=True):
        if 0 <= p < pdf.page_count:
            pdf.delete_page(p)
    pdf.save(out)
    pdf.close()
    print(f"已删除页面 {pages} -> {out}")
    return out


def encrypt4pdf(input_file, password, output_file=""):
    out = out_path(input_file, output_file, "_encrypted.pdf")
    ensure_dir(out)
    pdf = fitz.open(input_file)
    pdf.save(out, encryption=fitz.PDF_ENCRYPT_AES_256,
             owner_pw=password, user_pw=password)
    pdf.close()
    print(f"已加密 -> {out}")
    return out


def decrypt4pdf(input_file, password, output_file=""):
    out = out_path(input_file, output_file, "_decrypted.pdf")
    ensure_dir(out)
    pdf = fitz.open(input_file)
    if not pdf.authenticate(password):
        pdf.close()
        raise ValueError("密码错误，无法解密")
    pdf.save(out, encryption=fitz.PDF_ENCRYPT_NONE)
    pdf.close()
    print(f"已解密 -> {out}")
    return out


def _watermark_text(input_file, text, output_file, fontname="china-s", fontsize=40,
                    opacity=0.25):
    out = out_path(input_file, output_file, "_watermark.pdf")
    ensure_dir(out)
    pdf = fitz.open(input_file)
    fname = "china-s" if ("china" in str(fontname) or "cjk" in str(fontname)) else str(fontname)
    fontfile = "" if fname in ("china-s", "china-t", "helv", "times", "cour") else find_cjk_font()
    for page in pdf:
        if fontfile:
            page.insert_font(fontname=fname, fontfile=fontfile)
        r = page.rect
        # 平铺 30° 旋转水印（insert_text 的 rotate 仅支持 90 的倍数，故用 morph 旋转）
        step_x, step_y = 220, 160
        for y in range(40, int(r.height), step_y):
            for x in range(20, int(r.width), step_x):
                pt = fitz.Point(x, y)
                kwargs = dict(fontname=fname, fontsize=fontsize,
                              fill_opacity=opacity, color=(0.6, 0.6, 0.6),
                              morph=(pt, fitz.Matrix(30)))
                if fontfile:
                    kwargs["fontfile"] = fontfile
                page.insert_text(pt, str(text), **kwargs)
    pdf.save(out)
    pdf.close()
    print(f"已添加文字水印 -> {out}")
    return out


def add_text_watermark(input_file, text="python-office", output_file="",
                       fontname="china-s", fontsize=40):
    return _watermark_text(input_file, text, output_file, fontname, fontsize)


def add_watermark_by_parameters(input_file, mark_str, output_file=""):
    return _watermark_text(input_file, mark_str, output_file)


def add_mark(input_file, mark_str="python-office", output_file=""):
    return _watermark_text(input_file, mark_str, output_file)


def add_watermark(input_file, mark_str="python-office", fontsize=40, output_file=""):
    return _watermark_text(input_file, mark_str, output_file, fontsize=fontsize)


def add_img_water(input_file, mark_file, output_file=""):
    out = out_path(input_file, output_file, "_watermark.pdf")
    ensure_dir(out)
    pdf = fitz.open(input_file)
    for page in pdf:
        r = page.rect
        page.insert_image(fitz.Rect(r.width * 0.3, r.height * 0.4,
                                    r.width * 0.7, r.height * 0.7),
                          filename=mark_file, overlay=True, keep_proportion=True)
    pdf.save(out)
    pdf.close()
    print(f"已添加图片水印 -> {out}")
    return out
