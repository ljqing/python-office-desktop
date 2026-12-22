# -*- coding: utf-8 -*-
"""Markdown 后端（1 项）。"""
from __future__ import annotations

from pathlib import Path

from openpyxl import load_workbook

from ._helpers import ensure_dir, out_path, out_file


def _cell(v):
    if v is None:
        return ""
    return str(v).replace("|", "\\|").replace("\n", " ")


def excel2markdown(input_file, output_file="", sheet_name=""):
    output_file = out_file(output_file, Path(input_file).stem + ".md", ".md")
    wb = load_workbook(input_file, read_only=True, data_only=True)
    ws = wb[sheet_name] if sheet_name and sheet_name in wb.sheetnames else wb.active
    rows = list(ws.iter_rows(values_only=True))
    wb.close()
    if not rows:
        raise ValueError("Excel 为空")
    header = rows[0]
    lines = ["| " + " | ".join(_cell(c) for c in header) + " |",
             "| " + " | ".join("---" for _ in header) + " |"]
    for row in rows[1:]:
        lines.append("| " + " | ".join(_cell(c) for c in row) + " |")
    ensure_dir(output_file)
    with open(output_file, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print(f"已转换 {len(rows)-1} 行 -> {output_file}")
    return output_file
