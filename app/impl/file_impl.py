# -*- coding: utf-8 -*-
"""文件处理后端（10 项）。"""
from __future__ import annotations

import os
import shutil
from pathlib import Path

from openpyxl import Workbook, load_workbook

from ._helpers import ensure_dir, out_path, desktop_dir, out_dir, out_file


def _iter(path, suffix=""):
    p = Path(path)
    items = p.rglob("*") if p.is_dir() else [p]
    for item in items:
        if suffix and not str(item.name).lower().endswith(str(suffix).lower()):
            continue
        yield item


def replace4filename(path, del_content, replace_content="", dir_rename=True,
                     file_rename=True, suffix=""):
    p = Path(path)
    items = sorted(p.rglob("*"), key=lambda x: len(str(x)), reverse=True) if p.is_dir() else [p]
    changed = 0
    for item in items:
        if item.is_dir() and not dir_rename:
            continue
        if item.is_file() and not file_rename:
            continue
        if suffix and item.is_file() and not item.name.lower().endswith(str(suffix).lower()):
            continue
        if del_content in item.name:
            new = item.name.replace(del_content, replace_content)
            item.rename(item.parent / new)
            changed += 1
            print(f"重命名: {item.name} -> {new}")
    print(f"共重命名 {changed} 项")


def file_name_insert_content(file_path, insert_position, insert_content):
    p = Path(file_path)
    items = p.rglob("*") if p.is_dir() else [p]
    pos = int(insert_position)
    for item in sorted(items, key=lambda x: len(str(x)), reverse=True):
        stem, ext = item.stem, item.suffix
        new = stem[:pos] + str(insert_content) + stem[pos:] + ext
        item.rename(item.parent / new)
        print(f"重命名: {item.name} -> {new}")


def file_name_add_prefix(file_path, prefix_content):
    p = Path(file_path)
    items = p.rglob("*") if p.is_dir() else [p]
    for item in sorted(items, key=lambda x: len(str(x)), reverse=True):
        item.rename(item.parent / (str(prefix_content) + item.name))
        print(f"重命名: {item.name} -> {prefix_content}{item.name}")


def file_name_add_postfix(file_path, postfix_content):
    p = Path(file_path)
    items = p.rglob("*") if p.is_dir() else [p]
    for item in sorted(items, key=lambda x: len(str(x)), reverse=True):
        new = f"{item.stem}{postfix_content}{item.suffix}"
        item.rename(item.parent / new)
        print(f"重命名: {item.name} -> {new}")


def output_file_list_to_excel(dir_path, output_file=""):
    output_file = out_file(output_file, "file_list.xlsx", ".xlsx")
    wb = Workbook()
    ws = wb.active
    ws.append(["序号", "文件名", "类型", "大小(字节)", "路径"])
    files = sorted([f for f in Path(dir_path).rglob("*") if f.is_file()])
    for i, f in enumerate(files, 1):
        ws.append([i, f.name, f.suffix, f.stat().st_size, str(f)])
    ensure_dir(output_file)
    wb.save(output_file)
    print(f"已导出 {len(files)} 个文件清单 -> {output_file}")
    return output_file


def add_line_by_type(file_path, insert_text="", file_type=".py", output_path=""):
    outdir = Path(out_dir(output_path))
    outdir.mkdir(parents=True, exist_ok=True)
    files = [f for f in Path(file_path).rglob("*") if f.is_file() and f.name.endswith(file_type)]
    lines = insert_text.splitlines() if insert_text else []
    for f in files:
        content = f.read_text(encoding="utf-8", errors="ignore")
        new_content = "\n".join(lines) + "\n" + content if lines else content
        out = outdir / f.name
        out.write_text(new_content, encoding="utf-8")
        print(f"处理: {f.name} -> {out}")
    print(f"共处理 {len(files)} 个文件")


def search_specify_type_file(file_path, file_type):
    files = [f for f in Path(file_path).rglob("*") if f.is_file() and str(f.name).lower().endswith(str(file_type).lower())]
    for f in files:
        print(str(f))
    result = f"找到 {len(files)} 个 {file_type} 文件"
    print(result)
    return result


def group_by_name(path, output_path="", del_old_file=False):
    src = Path(path)
    s = str(output_path or "").strip()
    out = Path(out_dir(s)) if s and s not in (".", "./", ".\\") else Path(desktop_dir()) / f"grouped_{src.name}"
    out.mkdir(parents=True, exist_ok=True)
    groups = {}
    for f in src.iterdir():
        if f.is_file() and f.parent != out:
            # 用文件名第一个下划线前的部分作为组名
            key = f.stem.split("_")[0].split("-")[0] or "other"
            groups.setdefault(key, []).append(f)
    moved = 0
    for key, files in groups.items():
        gdir = out / key
        gdir.mkdir(exist_ok=True)
        for f in files:
            dest = gdir / f.name
            if del_old_file:
                shutil.move(str(f), str(dest))
            else:
                shutil.copy2(str(f), str(dest))
            moved += 1
    print(f"已将 {moved} 个文件分为 {len(groups)} 组 -> {out}")


def get_files(path, name="", suffix="", sub=False):
    p = Path(path)
    iterator = p.rglob("*") if sub else p.iterdir()
    files = []
    for f in iterator:
        if not f.is_file():
            continue
        if name and name not in f.name:
            continue
        if suffix and not f.name.lower().endswith(str(suffix).lower()):
            continue
        files.append(str(f))
    for f in files:
        print(f)
    result = f"找到 {len(files)} 个文件"
    print(result)
    return result


def batch_rename_by_excel(dir_path, excel_file):
    wb = load_workbook(excel_file, read_only=True, data_only=True)
    rows = list(wb.active.iter_rows(values_only=True))
    wb.close()
    if not rows:
        raise ValueError("Excel 为空")
    renamed = 0
    for row in rows:
        if len(row) < 2 or row[0] is None or row[1] is None:
            continue
        old, new = str(row[0]), str(row[1])
        src = Path(dir_path) / old
        if src.exists():
            src.rename(src.parent / new)
            renamed += 1
            print(f"重命名: {old} -> {new}")
        else:
            print(f"未找到: {old}")
    print(f"共重命名 {renamed} 个文件")
