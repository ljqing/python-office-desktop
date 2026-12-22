# -*- coding: utf-8 -*-
"""标注处理后端（3 项）。"""
from __future__ import annotations

import os
import xml.etree.ElementTree as ET
from pathlib import Path

from ._helpers import ensure_dir, out_file


def _image_exts():
    return (".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff")


def screen_unmarked_image(image_dir, label_dir, output_file=""):
    output_file = out_file(output_file, "unmarked.txt", ".txt")
    images = [f for f in Path(image_dir).rglob("*") if f.suffix.lower() in _image_exts()]
    unmarked = []
    for img in images:
        # 查找同名的 xml/json/txt 标注
        possible = [Path(label_dir) / (img.stem + ext) for ext in (".xml", ".json", ".txt")]
        if not any(p.exists() for p in possible):
            unmarked.append(str(img))
    ensure_dir(output_file)
    with open(output_file, "w", encoding="utf-8") as f:
        f.write("\n".join(unmarked))
    print(f"共 {len(images)} 张图像，未标注 {len(unmarked)} 张 -> {output_file}")
    return output_file


def change_label_in_xml(xml_dir, old_label, new_label):
    changed = 0
    for f in Path(xml_dir).rglob("*.xml"):
        try:
            tree = ET.parse(f)
            hits = 0
            for elem in tree.iter():
                # 处理 <name> 标签 或 文本内容
                if elem.text and elem.text.strip() == old_label:
                    elem.text = new_label
                    hits += 1
            if hits:
                tree.write(f, encoding="utf-8", xml_declaration=True)
                changed += 1
                print(f"{f.name}: 替换 {hits} 处")
        except ET.ParseError:
            print(f"跳过无效 XML: {f.name}")
    print(f"共修改 {changed} 个 XML 文件")


def screen_without_label_json_file(image_dir, label_dir, output_file=""):
    output_file = out_file(output_file, "unlabeled.txt", ".txt")
    images = [f for f in Path(image_dir).rglob("*") if f.suffix.lower() in _image_exts()]
    unlabeled = []
    for img in images:
        if not (Path(label_dir) / (img.stem + ".json")).exists():
            unlabeled.append(str(img))
    ensure_dir(output_file)
    with open(output_file, "w", encoding="utf-8") as f:
        f.write("\n".join(unlabeled))
    print(f"共 {len(images)} 张图像，无 JSON 标注 {len(unlabeled)} 张 -> {output_file}")
    return output_file
