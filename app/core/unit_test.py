# -*- coding: utf-8 -*-
"""单元测试套件：为全部 81 项技能生成独立测试夹具，执行并验证结果。

设计原则：
1. 所有输入与输出均落在系统临时目录，绝不触碰用户真实文件。
2. 每项技能按 (category, id) 精确定位，避免跨分类重名冲突。
3. 除生成文件存在外，还做格式可读性校验（DOCX/XLSX/PDF/图片/JSON 等）。
4. 依赖云密钥、真实微信窗口、Office COM、可选库的功能默认标记为「跳过」并说明原因，
   用户可选择「尝试执行外部依赖」以查看真实报错。
"""

from __future__ import annotations

import importlib
import importlib.util
import json
import os
import shutil
import tempfile
import threading
import time
import traceback
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from .engine import run_skill
from .registry import SKILLS, CATEGORIES
from .schema import R_FILE, R_FILES, R_TEXT, R_NONE

STATUS_PENDING = "pending"
STATUS_RUNNING = "running"
STATUS_PASSED = "passed"
STATUS_FAILED = "failed"
STATUS_SKIPPED = "skipped"

STATUS_LABEL = {
    STATUS_PENDING: "待执行",
    STATUS_RUNNING: "执行中",
    STATUS_PASSED: "通过",
    STATUS_FAILED: "失败",
    STATUS_SKIPPED: "跳过",
}


def _has_module(name: str) -> bool:
    try:
        return importlib.util.find_spec(name) is not None
    except Exception:
        return False


# ---------------------------------------------------------------- 跳过规则
EXTERNAL_DEPS: dict[tuple[str, str], str] = {
    # 云端 API 密钥
    ("image", "img2Cartoon"): "需百度 AI 图像美化 API Key / Secret",
    ("video", "audio2txt"): "需腾讯云 ASR 凭证",
    ("ocr", "VatInvoiceOCR2Excel"): "需百度 OCR 发票识别 AppID / APIKey",
    # 微信自动化（会操作真实微信窗口，禁止自动执行）
    ("wechat", "send_message"): "会操作真实微信窗口，需桌面微信 + PyOfficeRobot",
    ("wechat", "send_message_by_time"): "会操作真实微信窗口，需桌面微信 + PyOfficeRobot",
    ("wechat", "chat_by_keywords"): "会操作真实微信窗口，需桌面微信 + PyOfficeRobot",
    ("wechat", "send_file"): "会操作真实微信窗口，需桌面微信 + PyOfficeRobot",
    ("wechat", "group_send"): "会操作真实微信窗口，需桌面微信 + PyOfficeRobot",
    ("wechat", "receive_message"): "会操作真实微信窗口，需桌面微信 + PyOfficeRobot",
    ("wechat", "chat_robot"): "会操作真实微信窗口，需桌面微信 + PyOfficeRobot",
    # 本机 Office COM
    ("word", "docx2pdf"): "需本机安装 Microsoft Word（COM 转换）",
    ("word", "doc2docx"): "需本机安装 Microsoft Word（COM 转换）",
    ("word", "docx2doc"): "需本机安装 Microsoft Word（COM 转换）",
    ("ppt", "ppt2pdf"): "需本机安装 Microsoft PowerPoint（COM 转换）",
    ("ppt", "ppt2img"): "需本机安装 Microsoft PowerPoint（COM 转换）",
    ("ppt", "merge4ppt"): "需安装 python-pptx 依赖",
    # 可选第三方库 / 音频设备
    ("video", "video2mp3"): "需安装 moviepy 及 ffmpeg",
    ("video", "mark2video"): "需安装 moviepy 及 ffmpeg",
    ("video", "txt2mp3"): "需安装 pyttsx3 及系统语音引擎",
    ("video", "video_edit"): "需安装 moviepy 及 ffmpeg",
    ("image", "decode_qrcode"): "需安装 opencv-python 或 pyzbar",
}


def skip_reason(skill, include_external: bool) -> str:
    """返回跳过原因；空字符串表示可执行。"""
    key = (skill.category, skill.id)
    reason = EXTERNAL_DEPS.get(key, "")
    if not reason:
        return ""
    if include_external:
        return ""
    # 若运行环境已具备该依赖，则不跳过
    if key == ("image", "decode_qrcode") and (_has_module("cv2") or _has_module("pyzbar")):
        return ""
    if key == ("ppt", "merge4ppt") and _has_module("pptx"):
        return ""
    return reason


# ---------------------------------------------------------------- 测试夹具
class TestFixture:
    """在临时目录生成所有测试输入，提供每类测试的独立子目录。"""

    def __init__(self, base: str | None = None):
        self.base = Path(base or tempfile.mkdtemp(prefix="po_unittest_"))
        self.base.mkdir(parents=True, exist_ok=True)
        self._seq = 0
        self._build()

    def p(self, *parts) -> str:
        return str(self.base.joinpath(*parts))

    def fresh_dir(self, tag: str) -> str:
        """为会修改/重命名文件的技能创建独立目录。"""
        self._seq += 1
        d = self.base / f"work_{tag}_{self._seq:02d}"
        d.mkdir(parents=True, exist_ok=True)
        return str(d)

    def _make_pdf(self, path: str, pages: int = 2, password: str = ""):
        import pymupdf as fitz
        doc = fitz.open()
        for i in range(pages):
            page = doc.new_page(width=595, height=842)
            page.insert_text((56, 80), f"第 {i+1} 页 测试文档", fontname="china-s", fontsize=16)
            page.insert_text((56, 120), "PDF 转 Word 单元测试示例，包含中文与 English。",
                             fontname="china-s", fontsize=11)
            page.insert_text((56, 150), "自动化办公功能验证 - python-office desktop",
                             fontname="china-s", fontsize=10)
        kwargs = {}
        if password:
            kwargs.update(encryption=fitz.PDF_ENCRYPT_AES_256,
                          owner_pw="owner", user_pw=password)
        doc.save(path, **kwargs)
        doc.close()

    def _make_xlsx(self, path: str, with_dup: bool = False):
        from openpyxl import Workbook
        wb = Workbook()
        ws = wb.active
        ws.title = "Sheet1"
        ws.append(["name", "score", "group", "note"])
        rows = [
            ("张三", 88, "A", "测试"),
            ("李四", 92, "B", "测试"),
            ("王五", 75, "A", "示例"),
            ("赵六", 60, "B", "示例"),
        ]
        if with_dup:
            rows.append(rows[0])
        for r in rows:
            ws.append(r)
        ws2 = wb.create_sheet("Sheet2")
        ws2.append(["项目", "数值"])
        ws2.append(["甲", 10])
        wb.save(path)

    def _make_docx(self, path: str, with_image: bool = False):
        from docx import Document
        doc = Document()
        doc.add_heading("单元测试文档", level=1)
        doc.add_paragraph("这是用于验证 Word 功能的示例段落。")
        if with_image:
            doc.add_picture(self.img1, width=None)
        doc.save(path)

    def _build(self):
        from PIL import Image, ImageDraw
        import qrcode

        # 基础文本
        self.txt = self.p("sample.txt")
        Path(self.txt).write_text(
            "python-office 桌面客户端单元测试\n"
            "自动化办公 PDF Word Excel 图片 转换 合并 拆分 水印 二维码\n"
            "办公自动化 单元测试 文件处理 表格统计 数据导出 功能验证\n"
            "中文分词 词云 生成 示例文本内容 用于验证各项技能的执行结果\n"
            * 3, encoding="utf-8")

        # PDF
        self.pdf = self.p("sample.pdf")
        self._make_pdf(self.pdf, pages=2)
        self.pdf2 = self.p("sample2.pdf")
        self._make_pdf(self.pdf2, pages=1)
        self.pdf3 = self.p("sample3.pdf")
        self._make_pdf(self.pdf3, pages=3)
        self.enc_pdf = self.p("encrypted.pdf")
        self._make_pdf(self.enc_pdf, pages=1, password="1234")

        # Excel
        self.xlsx = self.p("sample.xlsx")
        self._make_xlsx(self.xlsx, with_dup=True)
        self.xlsx_b = self.p("sample_b.xlsx")
        self._make_xlsx(self.xlsx_b, with_dup=False)
        self.excel_dir = self.p("excel_batch")
        os.makedirs(self.excel_dir, exist_ok=True)
        self._make_xlsx(os.path.join(self.excel_dir, "a.xlsx"))
        self._make_xlsx(os.path.join(self.excel_dir, "b.xlsx"))

        # Word
        self.docx_dir = self.p("docx_batch")
        os.makedirs(self.docx_dir, exist_ok=True)
        self._make_docx(os.path.join(self.docx_dir, "d1.docx"))
        self._make_docx(os.path.join(self.docx_dir, "d2.docx"))
        self.docx_img = self.p("docx_with_img.docx")

        # 图片
        self.imgs_dir = self.p("imgs")
        os.makedirs(self.imgs_dir, exist_ok=True)
        self.img1 = os.path.join(self.imgs_dir, "img_01.png")
        for idx in range(3):
            im = Image.new("RGB", (240, 160), [(70, 120, 220), (220, 120, 70), (90, 180, 120)][idx])
            d = ImageDraw.Draw(im)
            d.rectangle((20, 20, 120, 90), outline=(255, 255, 255), width=3)
            d.text((30, 110), f"Sample {idx+1}", fill=(255, 255, 255))
            im.save(os.path.join(self.imgs_dir, f"img_{idx+1:02d}.png"))
        self.mark_png = self.p("mark.png")
        Image.new("RGBA", (120, 120), (255, 0, 0, 90)).save(self.mark_png)
        self.qr_png = self.p("qrcode.png")
        qrcode.make("https://www.python-office.com").save(self.qr_png)

        # 依赖图片生成的 docx
        self._make_docx(self.docx_img, with_image=True)

        # 文件类测试目录
        self.file_dir = self.p("files")
        os.makedirs(self.file_dir, exist_ok=True)
        for name in ("alpha_old.txt", "beta_old.txt", "gamma.log", "delta_old.txt"):
            Path(self.file_dir, name).write_text("内容 " + name, encoding="utf-8")
        self.py_dir = self.p("pyfiles")
        os.makedirs(self.py_dir, exist_ok=True)
        Path(self.py_dir, "demo.py").write_text("print('hello')\n", encoding="utf-8")

        # 文件重命名映射 Excel
        from openpyxl import Workbook
        wb = Workbook()
        ws = wb.active
        ws.append(["old.txt", "renamed.txt"])
        wb.save(self.p("rename_map.xlsx"))

        # 标注测试目录
        self.img_label_dir = self.p("label_images")
        self.xml_label_dir = self.p("label_xml")
        self.json_label_dir = self.p("label_json")
        for d in (self.img_label_dir, self.xml_label_dir, self.json_label_dir):
            os.makedirs(d, exist_ok=True)
        for name in ("pic_a.png", "pic_b.png"):
            Image.new("RGB", (60, 40), (120, 120, 120)).save(os.path.join(self.img_label_dir, name))
        Path(self.xml_label_dir, "pic_a.xml").write_text(
            "<annotation><object><name>cat</name></object></annotation>", encoding="utf-8")
        Path(self.json_label_dir, "pic_a.json").write_text('{"label": "cat"}', encoding="utf-8")
        self.xml_work_dir = self.p("xml_work")
        os.makedirs(self.xml_work_dir, exist_ok=True)
        Path(self.xml_work_dir, "a.xml").write_text(
            "<annotation><object><name>cat</name></object></annotation>", encoding="utf-8")

    def cleanup(self):
        try:
            shutil.rmtree(self.base, ignore_errors=True)
        except Exception:
            pass


# ---------------------------------------------------------------- 参数表
def build_params(skill, fx: TestFixture) -> dict:
    """按 (category, id) 返回该技能的测试参数。"""
    key = (skill.category, skill.id)
    O = lambda *parts: fx.p("out", *parts)  # noqa: E731

    params: dict[tuple[str, str], dict] = {
        # ---- PDF (13) ----
        ("pdf", "pdf2docx"): {"input_file": fx.pdf, "output_file": O("pdf2docx.docx"), "mode": "smart"},
        ("pdf", "pdf2imgs"): {"input_file": fx.pdf, "output_file": O("pdf2imgs.png"), "merge": True},
        ("pdf", "txt2pdf"): {"input_file": fx.txt, "output_file": O("txt2pdf.pdf")},
        ("pdf", "split4pdf"): {"input_file": fx.pdf, "output_file": O("split4pdf.pdf"),
                               "from_page": 0, "to_page": 1},
        ("pdf", "merge2pdf"): {"input_file_list": f"{fx.pdf}; {fx.pdf2}", "output_file": O("merge2pdf.pdf")},
        ("pdf", "del4pdf"): {"input_file": fx.pdf3, "page_nums": "1", "output_file": O("del4pdf.pdf")},
        ("pdf", "encrypt4pdf"): {"input_file": fx.pdf, "password": "1234", "output_file": O("encrypt4pdf.pdf")},
        ("pdf", "decrypt4pdf"): {"input_file": fx.enc_pdf, "password": "1234", "output_file": O("decrypt4pdf.pdf")},
        ("pdf", "add_text_watermark"): {"input_file": fx.pdf, "text": "TEST",
                                        "output_file": O("add_text_watermark.pdf")},
        ("pdf", "add_img_water"): {"input_file": fx.pdf, "mark_file": fx.mark_png,
                                   "output_file": O("add_img_water.pdf")},
        ("pdf", "add_watermark_by_parameters"): {"input_file": fx.pdf, "mark_str": "TEST",
                                                 "output_file": O("add_watermark_by_parameters.pdf")},
        ("pdf", "add_mark"): {"input_file": fx.pdf, "mark_str": "TEST", "output_file": O("add_mark.pdf")},
        ("pdf", "add_watermark"): {"input_file": fx.pdf, "mark_str": "TEST", "fontsize": 30,
                                   "output_file": O("pdf_add_watermark.pdf")},

        # ---- Excel (12) ----
        ("excel", "fake2excel"): {"columns": "name,phone,address", "rows": 5,
                                  "path": O("fake2excel.xlsx"), "language": "zh_CN"},
        ("excel", "merge2excel"): {"dir_path": fx.excel_dir, "output_file": O("merge2excel.xlsx")},
        ("excel", "sheet2excel"): {"file_path": fx.xlsx, "output_path": O("sheet2excel")},
        ("excel", "merge2sheet"): {"dir_path": fx.excel_dir, "output_sheet_name": "Sheet1",
                                   "output_excel_name": "out_merge2sheet"},
        ("excel", "find_excel_data"): {"search_key": "张三", "target_dir": fx.excel_dir},
        ("excel", "split_excel_by_column"): {"filepath": fx.xlsx, "column": 2},
        ("excel", "excel2pdf"): {"excel_path": fx.xlsx, "pdf_path": O("excel2pdf.pdf")},
        ("excel", "excel2csv"): {"input_file": fx.xlsx, "output_file": O("excel2csv.csv")},
        ("excel", "excel2json"): {"input_file": fx.xlsx, "output_file": O("excel2json.json")},
        ("excel", "excel_column_stats"): {"input_file": fx.xlsx, "column": "score"},
        ("excel", "excel_dedupe"): {"input_file": fx.xlsx, "output_file": O("excel_dedupe.xlsx")},
        ("excel", "excel_diff"): {"file_a": fx.xlsx, "file_b": fx.xlsx_b},

        # ---- Word (5) ----
        ("word", "docx2pdf"): {"path": fx.docx_img, "output_path": O("docx2pdf")},
        ("word", "merge4docx"): {"input_path": fx.docx_dir, "output_path": O("merge4docx"),
                                 "new_word_name": "merged.docx"},
        ("word", "doc2docx"): {"input_path": fx.p("fake.doc"), "output_path": O("doc2docx")},
        ("word", "docx2doc"): {"input_path": fx.docx_img, "output_path": O("docx2doc")},
        ("word", "docx4imgs"): {"word_path": fx.docx_img, "img_path": O("docx4imgs")},

        # ---- Image (9) ----
        ("image", "compress_image"): {"input_file": fx.img1, "output_file": O("compress.jpg"), "quality": 70},
        ("image", "image2gif"): {"input_dir": fx.imgs_dir, "output_file": O("image2gif.gif")},
        ("image", "add_watermark"): {"file": fx.img1, "mark": "TEST", "output_path": O("img_wm.png")},
        ("image", "img2Cartoon"): {"path": fx.img1, "client_api": "invalid", "client_secret": "invalid"},
        ("image", "down4img"): {"url": "https://www.python.org/static/img/python-logo.png",
                                "output_path": O("down4img"), "output_name": "logo", "type": "png"},
        ("image", "txt2wordcloud"): {"filename": fx.txt, "result_file": O("wordcloud.png")},
        ("image", "pencil4img"): {"input_img": fx.img1, "output_path": O("pencil.jpg")},
        ("image", "decode_qrcode"): {"qrcode_path": fx.qr_png},
        ("image", "del_watermark"): {"input_image": fx.img1, "output_image": O("del_watermark.jpg")},

        # ---- File (10) ----
        ("file", "replace4filename"): {"path": fx.fresh_dir("replace"), "del_content": "old",
                                       "replace_content": "new", "dir_rename": False, "file_rename": True},
        ("file", "file_name_insert_content"): {"file_path": fx.fresh_dir("insert"),
                                               "insert_position": 0, "insert_content": "PRE_"},
        ("file", "file_name_add_prefix"): {"file_path": fx.fresh_dir("prefix"), "prefix_content": "PRE_"},
        ("file", "file_name_add_postfix"): {"file_path": fx.fresh_dir("postfix"), "postfix_content": "_END"},
        ("file", "output_file_list_to_excel"): {"dir_path": fx.file_dir, "output_file": O("file_list.xlsx")},
        ("file", "add_line_by_type"): {"file_path": fx.py_dir, "insert_text": "# generated header",
                                       "file_type": ".py", "output_path": O("add_line")},
        ("file", "search_specify_type_file"): {"file_path": fx.file_dir, "file_type": ".txt"},
        ("file", "group_by_name"): {"path": fx.fresh_dir("group"), "output_path": O("grouped"),
                                    "del_old_file": False},
        ("file", "get_files"): {"path": fx.file_dir, "suffix": ".txt"},
        ("file", "batch_rename_by_excel"): {"dir_path": fx.fresh_dir("batch_rename"),
                                            "excel_file": fx.p("rename_map.xlsx")},

        # ---- PPT (3) ----
        ("ppt", "ppt2pdf"): {"path": fx.p("sample.pptx"), "output_path": O("ppt2pdf")},
        ("ppt", "ppt2img"): {"input_path": fx.p("sample.pptx"), "output_path": O("ppt2img")},
        ("ppt", "merge4ppt"): {"input_path": fx.p("ppt_batch"), "output_path": O("merge4ppt")},

        # ---- Video (5) ----
        ("video", "video2mp3"): {"path": fx.p("sample.mp4"), "output_path": O("video2mp3")},
        ("video", "audio2txt"): {"audio_path": fx.p("sample.wav"), "appid": "invalid",
                                 "secret_id": "invalid", "secret_key": "invalid"},
        ("video", "mark2video"): {"video_path": fx.p("sample.mp4"), "output_path": O("mark2video")},
        ("video", "txt2mp3"): {"content": "单元测试语音", "mp3": O("speech.mp3"), "speak": False},
        ("video", "video_edit"): {"operation": "cut_video", "input_video": fx.p("sample.mp4"),
                                  "start": 0.0, "end": 1.0, "output_file": O("edited.mp4")},

        # ---- Tools (10) ----
        ("tools", "transtools"): {"content": "你好世界", "to_lang": "en"},
        ("tools", "qrcodetools"): {"url": "https://www.python-office.com", "output": O("qrcode.png")},
        ("tools", "passwordtools"): {"len": 12},
        ("tools", "weather"): {"city": "北京"},
        ("tools", "url2ip"): {"url": "https://www.python.org"},
        ("tools", "lottery8ticket"): {},
        ("tools", "create_article"): {"theme": "单元测试", "line_num": 5},
        ("tools", "pwd4wifi"): {"len_pwd": 8, "count": 5, "output_file": O("wifi.txt")},
        ("tools", "net_speed_test"): {},
        ("tools", "course"): {},

        # ---- Markdown / Finance / OCR / Web ----
        ("markdown", "excel2markdown"): {"input_file": fx.xlsx, "output_file": O("excel2markdown.md")},
        ("finance", "t0"): {"buy_price": 10.0, "sale_price": 10.5, "shares": 1000},
        ("ocr", "VatInvoiceOCR2Excel"): {"input_path": fx.img1, "output_path": O("ocr"),
                                         "id": "invalid", "key": "invalid"},
        ("web", "url2ebook"): {"url": "https://example.com", "tile": "示例页面",
                               "output_path": O("ebook")},

        # ---- WeChat (7) ----
        ("wechat", "send_message"): {"who": "文件传输助手", "message": "测试"},
        ("wechat", "send_message_by_time"): {"who": "文件传输助手", "message": "测试", "time": "23:59:00"},
        ("wechat", "chat_by_keywords"): {"who": "文件传输助手", "keywords": "你好"},
        ("wechat", "send_file"): {"who": "文件传输助手", "file": fx.txt},
        ("wechat", "group_send"): {},
        ("wechat", "receive_message"): {"who": "文件传输助手", "txt": "msg.txt", "output_path": O("wx")},
        ("wechat", "chat_robot"): {"who": "文件传输助手"},

        # ---- Ruiming (3) ----
        ("ruiming", "screen_unmarked_image"): {"image_dir": fx.img_label_dir,
                                               "label_dir": fx.xml_label_dir,
                                               "output_file": O("unmarked.txt")},
        ("ruiming", "change_label_in_xml"): {"xml_dir": fx.xml_work_dir,
                                             "old_label": "cat", "new_label": "dog"},
        ("ruiming", "screen_without_label_json_file"): {"image_dir": fx.img_label_dir,
                                                        "label_dir": fx.json_label_dir,
                                                        "output_file": O("unlabeled.txt")},
    }
    return params.get(key, {})


# ---------------------------------------------------------------- 结果校验
def _verify_file(path: str) -> str:
    """校验生成文件是否存在、非空且格式可读；返回空串表示通过，否则返回错误说明。"""
    p = Path(path)
    if not p.exists():
        return "文件不存在"
    if p.is_dir():
        return ""
    size = p.stat().st_size
    if size == 0:
        return "文件为空(0 字节)"
    ext = p.suffix.lower()
    try:
        if ext == ".docx":
            from docx import Document
            Document(str(p))
        elif ext == ".xlsx":
            from openpyxl import load_workbook
            wb = load_workbook(str(p), read_only=True)
            wb.close()
        elif ext == ".pdf":
            import pymupdf as fitz
            d = fitz.open(str(p))
            if d.page_count == 0:
                d.close()
                return "PDF 页数为 0"
            d.close()
        elif ext in (".png", ".jpg", ".jpeg", ".gif", ".bmp", ".webp"):
            from PIL import Image
            with Image.open(str(p)) as im:
                im.verify()
        elif ext == ".json":
            with open(p, encoding="utf-8") as f:
                json.load(f)
        elif ext in (".csv", ".md", ".txt", ".xml", ".py"):
            with open(p, encoding="utf-8", errors="ignore") as f:
                f.read(4096)
    except Exception as e:
        return f"文件内容校验失败: {type(e).__name__}: {e}"
    return ""


def verify_result(skill, result) -> tuple[bool, str]:
    """根据技能期望结果类型验证执行结果。"""
    if not result.ok:
        last = [ln for ln in result.error.strip().splitlines() if ln.strip()]
        return False, last[-1][:300] if last else "执行异常"

    files = [f for f in result.files if f]
    if skill.result in (R_FILE, R_FILES):
        if not files:
            return False, "未生成任何结果文件"
        bad = []
        for f in files:
            err = _verify_file(f)
            if err:
                bad.append(f"{Path(f).name}: {err}")
        if bad:
            return False, "; ".join(bad)
        names = "、".join(Path(f).name for f in files[:3])
        more = f" 等 {len(files)} 个文件" if len(files) > 3 else ""
        return True, f"生成并校验 {len(files)} 个文件：{names}{more}"

    if skill.result == R_TEXT:
        if not result.text.strip():
            return False, "无文本输出"
        summary = result.text.strip().splitlines()[-1][:120]
        return True, f"输出文本：{summary}"

    # R_NONE：无异常即通过，日志非空
    if result.text.strip():
        summary = result.text.strip().splitlines()[-1][:120]
        return True, summary
    return True, "执行完成（无输出）"


# ---------------------------------------------------------------- 数据结构
@dataclass
class TestCase:
    skill_id: str
    skill_name: str
    category: str
    category_name: str
    status: str = STATUS_PENDING
    message: str = ""
    elapsed: float = 0.0
    log: str = ""
    files: list = field(default_factory=list)


@dataclass
class TestReport:
    cases: list = field(default_factory=list)
    started_at: str = ""
    duration: float = 0.0

    @property
    def passed(self) -> int:
        return sum(1 for c in self.cases if c.status == STATUS_PASSED)

    @property
    def failed(self) -> int:
        return sum(1 for c in self.cases if c.status == STATUS_FAILED)

    @property
    def skipped(self) -> int:
        return sum(1 for c in self.cases if c.status == STATUS_SKIPPED)

    def to_text(self) -> str:
        lines = [
            "python-office 桌面版 · 单元测试报告",
            f"执行时间: {self.started_at}   总耗时: {self.duration:.1f}s",
            f"总计 {len(self.cases)} 项 | 通过 {self.passed} | 失败 {self.failed} | 跳过 {self.skipped}",
            "=" * 72,
        ]
        for c in self.cases:
            icon = {STATUS_PASSED: "✓", STATUS_FAILED: "✗", STATUS_SKIPPED: "○"}.get(c.status, "·")
            lines.append(f"[{icon} {STATUS_LABEL[c.status]}] {c.category_name} / {c.skill_name} ({c.skill_id}) "
                         f"{c.elapsed:.2f}s")
            if c.message:
                lines.append(f"    {c.message}")
        return "\n".join(lines)


# ---------------------------------------------------------------- 执行器
def run_all_tests(include_external: bool = False,
                  cleanup: bool = True,
                  cancel_event: threading.Event | None = None,
                  progress_cb=None) -> TestReport:
    """串行执行全部 81 项技能测试。progress_cb(index, total, case) 在每项完成后调用。"""
    cat_names = {c.key: c.name for c in CATEGORIES}
    report = TestReport(started_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    fx = TestFixture()
    old_cwd = os.getcwd()
    t0 = time.time()
    try:
        os.chdir(fx.base)  # 让使用相对路径的技能输出到临时目录
        total = len(SKILLS)
        for idx, skill in enumerate(SKILLS):
            if cancel_event is not None and cancel_event.is_set():
                break
            case = TestCase(skill.id, skill.name, skill.category, cat_names.get(skill.category, skill.category))
            reason = skip_reason(skill, include_external)
            if reason:
                case.status = STATUS_SKIPPED
                case.message = reason
            else:
                case.status = STATUS_RUNNING
                if progress_cb:
                    progress_cb(idx, total, case)
                s0 = time.time()
                try:
                    params = build_params(skill, fx)
                    result = run_skill(skill.id, params, skill=skill)
                    ok, msg = verify_result(skill, result)
                    case.status = STATUS_PASSED if ok else STATUS_FAILED
                    case.message = msg
                    case.log = result.text.strip()
                    case.files = [f for f in result.files if f]
                except Exception:
                    case.status = STATUS_FAILED
                    case.message = traceback.format_exc().strip().splitlines()[-1][:300]
                    case.log = traceback.format_exc()
                case.elapsed = time.time() - s0
            report.cases.append(case)
            if progress_cb:
                progress_cb(idx, total, case)
    finally:
        try:
            os.chdir(old_cwd)
        except Exception:
            pass
        if cleanup:
            fx.cleanup()
        report.duration = time.time() - t0
    return report
