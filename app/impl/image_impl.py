# -*- coding: utf-8 -*-
"""图像处理后端（9 项），基于 Pillow / OpenCV / wordcloud。"""
from __future__ import annotations

import os
import re
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from ._helpers import ensure_dir, find_cjk_font, human_size, desktop_dir, out_dir, out_file, ensure_suffix


def _font(size, path=""):
    p = path or find_cjk_font()
    try:
        if p:
            return ImageFont.truetype(p, size)
    except Exception:
        pass
    return ImageFont.load_default()


def compress_image(input_file, output_file="", quality=80):
    output_file = out_file(output_file, f"{Path(input_file).stem}_compressed.jpg", ".jpg")
    ensure_dir(output_file)
    img = Image.open(input_file)
    if img.mode in ("RGBA", "P", "LA"):
        img = img.convert("RGB")
    img.save(output_file, quality=int(quality), optimize=True)
    before = os.path.getsize(input_file)
    after = os.path.getsize(output_file)
    print(f"压缩完成: {human_size(before)} -> {human_size(after)} -> {output_file}")
    return output_file


def image2gif(input_dir, output_file="", duration=500):
    output_file = out_file(output_file, "image2gif.gif", ".gif")
    ensure_dir(output_file)
    exts = ("*.png", "*.jpg", "*.jpeg", "*.bmp", "*.gif")
    files = []
    for e in exts:
        files.extend(Path(input_dir).glob(e))
    files = sorted(set(files))
    if not files:
        raise ValueError("目录中没有图片")
    imgs = []
    for f in files:
        im = Image.open(f).convert("RGB")
        im.thumbnail((640, 640))
        imgs.append(im)
    imgs[0].save(output_file, save_all=True, append_images=imgs[1:],
                 duration=int(duration), loop=0)
    print(f"已合成 {len(imgs)} 张图片为 GIF -> {output_file}")
    return output_file


def add_watermark(file, mark, output_path="", color="#eaeaea", size=30,
                  opacity=0.35, space=200, angle=30):
    img = Image.open(file).convert("RGBA")
    w, h = img.size
    watermark = Image.new("RGBA", img.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(watermark)
    font = _font(int(size))
    r, g, b = _hex_rgb(color)
    alpha = int(255 * float(opacity))
    txt_w = max(1, draw.textlength(str(mark), font=font))
    step_x = max(int(space), int(txt_w) + 40)
    step_y = max(int(space), int(size) * 3)
    for y in range(0, h + step_y, step_y):
        for x in range(0, w + step_x, step_x):
            draw.text((x, y), str(mark), font=font, fill=(r, g, b, alpha))
    rotated = watermark.rotate(int(angle), expand=False)
    out = Image.alpha_composite(img, rotated).convert("RGB")
    out_path = out_file(output_path, Path(file).stem + "_wm.png", ".png")
    ensure_dir(out_path)
    out.save(out_path)
    print(f"已添加水印 -> {out_path}")
    return out_path


def _hex_rgb(color):
    color = str(color).lstrip("#")
    if len(color) == 3:
        color = "".join(c * 2 for c in color)
    try:
        return tuple(int(color[i:i+2], 16) for i in (0, 2, 4))
    except Exception:
        return (234, 234, 234)


def img2Cartoon(path, client_api="", client_secret=""):
    """通过百度图像美化 API 转卡通，返回图片。"""
    import base64
    import requests
    if not client_api or not client_secret:
        raise ValueError("缺少百度 API Key / Secret")
    token_url = ("https://aip.baidubce.com/oauth/2.0/token"
                 f"?grant_type=client_credentials&client_id={client_api}&client_secret={client_secret}")
    token = requests.get(token_url, timeout=15).json().get("access_token")
    if not token:
        raise RuntimeError("获取百度 token 失败，请检查 API Key / Secret")
    with open(path, "rb") as f:
        image = base64.b64encode(f.read()).decode()
    api = f"https://aip.baidubce.com/rest/2.0/image-process/v1/selfie_anime?access_token={token}"
    resp = requests.post(api, data={"image": image}, timeout=30).json()
    if "error_code" in resp:
        raise RuntimeError(f"百度 API 错误: {resp.get('error_msg')}")
    import base64 as b64
    out = out_file("", Path(path).stem + "_cartoon.png", ".png")
    ensure_dir(out)
    with open(out, "wb") as f:
        f.write(b64.b64decode(resp["image"]))
    print(f"卡通化完成 -> {out}")
    return out


def down4img(url, output_path="", output_name="down4img", type="jpg"):
    import requests
    outdir = out_dir(output_path)
    os.makedirs(outdir, exist_ok=True)
    resp = requests.get(url, timeout=30, headers={"User-Agent": "Mozilla/5.0"})
    resp.raise_for_status()
    ext = str(type or "jpg").lstrip(".")
    name = str(output_name or "down4img")
    if not Path(name).suffix:
        name = f"{name}.{ext}"
    out = os.path.join(outdir, name)
    with open(out, "wb") as f:
        f.write(resp.content)
    print(f"已下载 {human_size(len(resp.content))} -> {out}")
    return out


def txt2wordcloud(filename, color="white", result_file=""):
    import jieba
    from wordcloud import WordCloud
    result_file = out_file(result_file, "wordcloud.png", ".png")
    with open(filename, "r", encoding="utf-8", errors="ignore") as f:
        text = f.read()
    words = " ".join(jieba.cut(text))
    font = find_cjk_font()
    wc = WordCloud(width=800, height=600, background_color=color,
                   font_path=font or None, max_words=200)
    wc.generate(words)
    ensure_dir(result_file)
    wc.to_file(result_file)
    print(f"词云已生成 -> {result_file}")
    return result_file


def pencil4img(input_img, output_path="", output_name="pencil4img.jpg"):
    import numpy as np
    out_name = str(output_name or "pencil4img.jpg")
    if not Path(out_name).suffix:
        out_name += ".jpg"
    op = out_file(output_path, out_name, ".jpg")
    img = Image.open(input_img).convert("L")
    arr = np.asarray(img, dtype="float32") / 255.0
    inverted = 1.0 - arr
    blurred = np.asarray(Image.fromarray((inverted * 255).astype("uint8")).filter(
        __import__("PIL.ImageFilter", fromlist=["GaussianBlur"]).GaussianBlur(21)), dtype="float32") / 255.0
    with np.errstate(divide="ignore", invalid="ignore"):
        result = arr / (1.0 - blurred + 1e-6)
    result = (np.clip(result, 0, 1) * 255).astype("uint8")
    out_img = Image.fromarray(result)
    ensure_dir(op)
    out_img.save(op)
    print(f"铅笔画已生成 -> {op}")
    return op


def decode_qrcode(qrcode_path):
    from ._helpers import find_cjk_font  # noqa
    try:
        import cv2
        img = cv2.imread(qrcode_path)
        detector = cv2.QRCodeDetector()
        data, pts, _ = detector.detectAndDecode(img)
        if data:
            print(f"二维码内容: {data}")
            return data
    except Exception:
        pass
    # 回退到 pyzbar
    try:
        from pyzbar.pyzbar import decode as zdecode
        img = Image.open(qrcode_path)
        results = zdecode(img)
        data = results[0].data.decode("utf-8") if results else ""
        print(f"二维码内容: {data}")
        return data
    except Exception:
        raise RuntimeError("未能识别二维码，请安装 opencv-python 或 pyzbar")


def del_watermark(input_image, output_image=""):
    """基于颜色范围的近似去水印：将浅灰/近白水印像素替换为邻域中值。"""
    import numpy as np
    output_image = out_file(output_image, Path(input_image).stem + "_del_watermark.jpg", ".jpg")
    from PIL import ImageFilter
    img = Image.open(input_image).convert("RGB")
    arr = np.asarray(img).astype("int16")
    # 检测高亮度、低饱和度的近似水印区域
    mx = arr.max(axis=2)
    mn = arr.min(axis=2)
    mask = (mx > 175) & ((mx - mn) < 35)
    mask_img = Image.fromarray((mask * 255).astype("uint8"))
    mask_img = mask_img.filter(ImageFilter.MaxFilter(5))
    mask = np.asarray(mask_img) > 0
    median = np.asarray(img.filter(ImageFilter.MedianFilter(size=7)))
    result = arr.copy()
    result[mask] = median[mask]
    out = Image.fromarray(np.clip(result, 0, 255).astype("uint8"))
    ensure_dir(output_image)
    out.save(output_image)
    print(f"水印处理完成 -> {output_image}")
    return output_image
