# -*- coding: utf-8 -*-
"""OCR 后端（1 项）：增值税发票识别。"""
from __future__ import annotations

import os
from pathlib import Path

from openpyxl import Workbook

from ._helpers import ensure_dir, desktop_dir, out_dir, ensure_suffix


def VatInvoiceOCR2Excel(input_path, output_path="", output_excel="VatInvoiceOCR2Excel.xlsx",
                        id="", key="", file_name=False, trans=False):
    """调用百度 OCR 增值税发票识别，结果导出 Excel。"""
    import base64
    import requests

    if not id or not key:
        raise ValueError("缺少百度 OCR 的 AppID / APIKey，请在参数中填写")

    # 获取 access token
    token_url = ("https://aip.baidubce.com/oauth/2.0/token"
                 f"?grant_type=client_credentials&client_id={id}&client_secret={key}")
    token = requests.get(token_url, timeout=15).json().get("access_token")
    if not token:
        raise RuntimeError("获取百度 token 失败，请检查 AppID / APIKey")

    api = ("https://aip.baidubce.com/rest/2.0/ocr/v1/vat_invoice"
           f"?access_token={token}")

    images = []
    p = Path(input_path)
    if p.is_dir():
        images = sorted([f for f in p.iterdir() if f.suffix.lower() in (".jpg", ".png", ".jpeg", ".bmp")])
    elif p.is_file():
        images = [p]
    if not images:
        raise ValueError("没有找到发票图片")

    output_path = out_dir(output_path)
    os.makedirs(output_path, exist_ok=True)
    wb = Workbook()
    wb.remove(wb.active)
    total = 0
    for img in images:
        with open(img, "rb") as f:
            image = base64.b64encode(f.read()).decode()
        resp = requests.post(api, data={"image": image, "recognize_granularity": "small"},
                             timeout=30).json()
        if "error_code" in resp:
            print(f"跳过 {img.name}: {resp.get('error_msg')}")
            continue
        sheet = wb.create_sheet((img.stem if file_name else f"Sheet{total+1}")[:31])
        sheet.append(["字段", "值"])
        words = resp.get("words_result", {})
        for field, obj in words.items():
            value = obj.get("word", "") if isinstance(obj, dict) else str(obj)
            sheet.append([field, value])
            total += 1
    out = os.path.join(output_path, ensure_suffix(str(output_excel), ".xlsx"))
    wb.save(out)
    print(f"已识别 {len(images)} 张发票，{total} 个字段 -> {out}")
    return out
