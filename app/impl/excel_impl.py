# -*- coding: utf-8 -*-
"""Excel 处理后端（12 项），基于 openpyxl。"""
from __future__ import annotations

import csv
import json
import os
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font

from ._helpers import ensure_dir, desktop_dir, out_file, out_dir, ensure_suffix


def _columns_list(columns):
    if isinstance(columns, (list, tuple)):
        return [str(c) for c in columns]
    return [c.strip() for c in str(columns).replace("，", ",").split(",") if c.strip()]


def fake2excel(columns="name,phone,address", rows=10, path="",
               language="zh_CN"):
    from faker import Faker
    fake = Faker(language)
    path = out_file(path, "fake2excel.xlsx", ".xlsx")
    cols = _columns_list(columns)
    wb = Workbook()
    ws = wb.active
    ws.title = "Sheet1"
    ws.append(cols)
    supported = {
        "name": lambda: fake.name(),
        "phone": lambda: fake.phone_number(),
        "email": lambda: fake.email(),
        "address": lambda: fake.address().replace("\n", " "),
        "company": lambda: fake.company(),
        "job": lambda: fake.job(),
        "date": lambda: str(fake.date()),
        "id": lambda: str(fake.random_number(digits=10)),
        "city": lambda: fake.city(),
        "text": lambda: fake.text(max_nb_chars=20),
    }
    for _ in range(int(rows)):
        row = []
        for c in cols:
            key = c.lower()
            gen = supported.get(key)
            row.append(gen() if gen else fake.word())
        ws.append(row)
    for cell in ws[1]:
        cell.font = Font(bold=True)
    ensure_dir(path)
    wb.save(path)
    print(f"已生成 {rows} 行模拟数据 -> {path}")
    return path


def merge2excel(dir_path, output_file=""):
    output_file = out_file(output_file, "merge2excel.xlsx", ".xlsx")
    wb = Workbook()
    wb.remove(wb.active)
    files = sorted(Path(dir_path).glob("*.xls*"))
    for f in files:
        src = load_workbook(f, read_only=True, data_only=True)
        for ws in src.worksheets:
            title = ws.title[:31]
            dest = wb.create_sheet(title=title)
            for row in ws.iter_rows(values_only=True):
                dest.append(row)
        src.close()
    ensure_dir(output_file)
    wb.save(output_file)
    print(f"已合并 {len(files)} 个文件 -> {output_file}")
    return output_file


def sheet2excel(file_path, output_path=""):
    outdir = out_dir(output_path)
    os.makedirs(outdir, exist_ok=True)
    wb = load_workbook(file_path, data_only=True)
    results = []
    for ws in wb.worksheets:
        nwb = Workbook()
        nws = nwb.active
        nws.title = ws.title[:31]
        for row in ws.iter_rows(values_only=True):
            nws.append(row)
        out = os.path.join(outdir, f"{Path(file_path).stem}_{ws.title[:20]}.xlsx")
        nwb.save(out)
        results.append(out)
    wb.close()
    print(f"已拆分为 {len(results)} 个文件 -> {outdir}")
    return results


def merge2sheet(dir_path, output_sheet_name="Sheet1", output_excel_name="merge2sheet"):
    wb = Workbook()
    ws = wb.active
    ws.title = output_sheet_name[:31]
    count = 0
    for f in sorted(Path(dir_path).glob("*.xls*")):
        src = load_workbook(f, read_only=True, data_only=True)
        for s in src.worksheets:
            for row in s.iter_rows(values_only=True):
                ws.append(row)
                count += 1
        src.close()
    out = out_file("", str(output_excel_name or "merge2sheet"), ".xlsx")
    ensure_dir(out)
    wb.save(out)
    print(f"已合并 {count} 行到单 Sheet -> {out}")
    return out


def find_excel_data(search_key, target_dir):
    hits = 0
    for f in Path(target_dir).rglob("*.xls*"):
        try:
            wb = load_workbook(f, read_only=True, data_only=True)
            for ws in wb.worksheets:
                for ri, row in enumerate(ws.iter_rows(values_only=True), 1):
                    for ci, val in enumerate(row, 1):
                        if val is not None and search_key in str(val):
                            print(f"命中: {f.name} / {ws.title} / 第{ri}行{ci}列: {val}")
                            hits += 1
            wb.close()
        except Exception as e:
            print(f"跳过 {f.name}: {e}")
    print(f"共找到 {hits} 处匹配")
    return f"共找到 {hits} 处匹配"


def split_excel_by_column(filepath, column=0, worksheet_name=""):
    wb = load_workbook(filepath, data_only=True)
    ws = wb[worksheet_name] if worksheet_name and worksheet_name in wb.sheetnames else wb.active
    rows = list(ws.iter_rows(values_only=True))
    if not rows:
        wb.close()
        raise ValueError("Excel 为空")
    header, data = rows[0], rows[1:]
    groups = {}
    for row in data:
        key = str(row[column]) if column < len(row) else ""
        groups.setdefault(key, []).append(row)
    outdir = Path(desktop_dir()) / f"{Path(filepath).stem}_split"
    outdir.mkdir(parents=True, exist_ok=True)
    results = []
    for key, group in groups.items():
        nwb = Workbook()
        nws = nwb.active
        nws.append(header)
        for row in group:
            nws.append(row)
        safe = "".join(c for c in key if c not in '\\/:*?"<>|')[:20] or "empty"
        out = outdir / f"{safe}.xlsx"
        nwb.save(out)
        results.append(str(out))
    wb.close()
    print(f"按列拆分为 {len(results)} 个文件 -> {outdir}")
    return results


def excel2pdf(excel_path, pdf_path="", sheet_id=0):
    import fitz
    pdf_path = out_file(pdf_path, Path(excel_path).stem + ".pdf", ".pdf")
    ensure_dir(pdf_path)
    wb = load_workbook(excel_path, data_only=True)
    ws = wb.worksheets[int(sheet_id)]
    rows = list(ws.iter_rows(values_only=True))
    doc = fitz.open()
    page = doc.new_page(width=842, height=595)  # A4 横向
    from ._helpers import find_cjk_font
    fontfile = find_cjk_font()
    fname = "cjk" if fontfile else "helv"
    if fontfile:
        page.insert_font(fontname=fname, fontfile=fontfile)
    x, y, rowh = 30, 30, 20
    for row in rows:
        line = "   |   ".join("" if v is None else str(v) for v in row)
        page.insert_text((x, y), line[:120], fontname=fname, fontsize=9,
                         fontfile=fontfile or None)
        y += rowh
        if y > 560:
            page = doc.new_page(width=842, height=595)
            if fontfile:
                page.insert_font(fontname=fname, fontfile=fontfile)
            y = 30
    doc.save(pdf_path)
    doc.close(); wb.close()
    print(f"已导出 PDF -> {pdf_path}")
    return pdf_path


def excel2csv(input_file, output_file=""):
    output_file = out_file(output_file, Path(input_file).stem + ".csv", ".csv")
    ensure_dir(output_file)
    wb = load_workbook(input_file, read_only=True, data_only=True)
    ws = wb.active
    with open(output_file, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        for row in ws.iter_rows(values_only=True):
            writer.writerow(["" if v is None else v for v in row])
    wb.close()
    print(f"已导出 CSV -> {output_file}")
    return output_file


def excel2json(input_file, output_file=""):
    output_file = out_file(output_file, Path(input_file).stem + ".json", ".json")
    ensure_dir(output_file)
    wb = load_workbook(input_file, read_only=True, data_only=True)
    ws = wb.active
    rows = list(ws.iter_rows(values_only=True))
    header = [str(c) for c in rows[0]] if rows else []
    data = [dict(zip(header, r)) for r in rows[1:]]
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2, default=str)
    wb.close()
    print(f"已导出 JSON ({len(data)} 条) -> {output_file}")
    return output_file


def excel_column_stats(input_file, column="0"):
    wb = load_workbook(input_file, read_only=True, data_only=True)
    ws = wb.active
    rows = list(ws.iter_rows(values_only=True))
    header = list(rows[0]) if rows else []
    # 解析列
    idx = None
    if str(column).isdigit():
        idx = int(column)
    else:
        for i, h in enumerate(header):
            if str(h) == column:
                idx = i
                break
    if idx is None:
        idx = 0
    values = []
    for r in rows[1:]:
        if idx < len(r):
            try:
                values.append(float(r[idx]))
            except (ValueError, TypeError):
                pass
    wb.close()
    if not values:
        raise ValueError("该列没有可统计的数值")
    result = (f"列: {header[idx] if idx < len(header) else idx}\n"
              f"计数: {len(values)}\n求和: {sum(values):.4f}\n"
              f"均值: {sum(values)/len(values):.4f}\n"
              f"最大: {max(values):.4f}\n最小: {min(values):.4f}")
    print(result)
    return result


def excel_dedupe(input_file, output_file=""):
    output_file = out_file(output_file, Path(input_file).stem + "_dedup.xlsx", ".xlsx")
    ensure_dir(output_file)
    wb = load_workbook(input_file, data_only=True)
    ws = wb.active
    seen = set()
    unique_rows = []
    removed = 0
    for row in ws.iter_rows(values_only=True):
        key = tuple(row)
        if key in seen:
            removed += 1
        else:
            seen.add(key)
            unique_rows.append(row)
    wb.close()
    nwb = Workbook()
    nws = nwb.active
    for row in unique_rows:
        nws.append(row)
    nwb.save(output_file)
    kept = len(unique_rows)
    print(f"去重完成，保留 {kept} 行，删除 {removed} 行 -> {output_file}")
    return output_file


def excel_diff(file_a, file_b):
    def read(f):
        wb = load_workbook(f, read_only=True, data_only=True)
        rows = [tuple(r) for r in wb.active.iter_rows(values_only=True)]
        wb.close()
        return rows
    a, b = read(file_a), read(file_b)
    sa, sb = set(a), set(b)
    only_a = sa - sb
    only_b = sb - sa
    result = (f"文件 A 行数: {len(a)}\n文件 B 行数: {len(b)}\n"
              f"仅在 A 中的行: {len(only_a)}\n仅在 B 中的行: {len(only_b)}")
    for row in list(only_a)[:10]:
        result += f"\n  [仅A] {row}"
    for row in list(only_b)[:10]:
        result += f"\n  [仅B] {row}"
    print(result)
    return result
