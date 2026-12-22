# -*- coding: utf-8 -*-
"""实用工具后端（10 项）。"""
from __future__ import annotations

import os
import random
import secrets
import socket
import string
from pathlib import Path

from ._helpers import ensure_dir, desktop_dir, out_file


def transtools(content, to_lang="en", from_lang="auto"):
    """在线翻译：优先 Google 免费接口，失败自动切换 MyMemory。"""
    import requests
    errors = []
    try:
        url = "https://translate.googleapis.com/translate_a/single"
        params = {"client": "gtx", "sl": from_lang, "tl": to_lang,
                  "dt": "t", "q": content}
        resp = requests.get(url, params=params, timeout=10,
                            headers={"User-Agent": "Mozilla/5.0"})
        data = resp.json()
        translated = "".join(item[0] for item in data[0] if item[0])
        if translated:
            print(f"翻译结果: {translated}")
            return translated
    except Exception as e:
        errors.append(f"Google: {type(e).__name__}")

    try:
        src = "autodetect" if from_lang == "auto" else from_lang
        resp = requests.get("https://api.mymemory.translated.net/get",
                            params={"q": content, "langpair": f"{src}|{to_lang}"},
                            timeout=15, headers={"User-Agent": "Mozilla/5.0"})
        data = resp.json()
        translated = (data.get("responseData") or {}).get("translatedText", "")
        if translated and "MYMEMORY WARNING" not in translated.upper():
            print(f"翻译结果: {translated}")
            return translated
        errors.append("MyMemory: 无有效结果")
    except Exception as e:
        errors.append(f"MyMemory: {type(e).__name__}")

    raise RuntimeError(f"翻译失败（请检查网络）: {'; '.join(errors)}")


def qrcodetools(url, output=""):
    import qrcode
    output = out_file(output, "qrcode_img.png", ".png")
    ensure_dir(output)
    qr = qrcode.QRCode(version=None, error_correction=qrcode.constants.ERROR_CORRECT_M,
                       box_size=10, border=4)
    qr.add_data(url)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    img.save(output)
    print(f"二维码已生成 -> {output}")
    return output


def passwordtools(len=12):
    chars = string.ascii_letters + string.digits + "!@#$%^&*()-_=+[]{}"
    pwd = "".join(secrets.choice(chars) for _ in range(int(len)))
    print(f"生成的密码: {pwd}")
    return pwd


def weather(city=""):
    """通过 wttr.in 查询天气。"""
    import requests
    url = f"https://wttr.in/{city}?format=3" if city else "https://wttr.in/?format=3"
    try:
        resp = requests.get(url, timeout=20, headers={"User-Agent": "curl"})
        result = resp.text.strip()
    except Exception as e:
        raise RuntimeError(f"查询天气失败（请检查网络）: {e}")
    print(result)
    return result


def url2ip(url):
    host = url.strip()
    if "://" in host:
        from urllib.parse import urlparse
        host = urlparse(host).hostname or host
    host = host.split("/")[0].split(":")[0]
    try:
        ip = socket.gethostbyname(host)
    except socket.gaierror as e:
        raise RuntimeError(f"无法解析 {host}: {e}")
    print(f"{host} -> {ip}")
    return ip


def lottery8ticket():
    red = sorted(random.sample(range(1, 34), 6))
    blue = random.randint(1, 16)
    result = f"红球: {' '.join(f'{n:02d}' for n in red)}  蓝球: {blue:02d}"
    print(result)
    return result


def create_article(theme, line_num=50):
    from faker import Faker
    fake = Faker("zh_CN")
    lines = [f"# {theme}", ""]
    for _ in range(int(line_num)):
        lines.append(fake.paragraph(nb_sentences=random.randint(2, 5)))
    out = out_file("", f"{theme[:10]}_article.md", ".md")
    ensure_dir(out)
    with open(out, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print(f"文章已生成 -> {out}")
    return out


def pwd4wifi(len_pwd=8, count=20, output_file=""):
    output_file = out_file(output_file, "wifi_passwords.txt", ".txt")
    chars = string.ascii_letters + string.digits
    lines = ["".join(secrets.choice(chars) for _ in range(int(len_pwd)))
             for _ in range(int(count))]
    ensure_dir(output_file)
    with open(output_file, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print(f"已生成 {len(lines)} 个 WiFi 密码 -> {output_file}")
    return output_file


def net_speed_test():
    """通过下载测试文件测速。"""
    import time
    import requests
    url = "https://speed.cloudflare.com/__down?bytes=10000000"
    try:
        t0 = time.time()
        resp = requests.get(url, timeout=30, stream=True)
        size = 0
        for chunk in resp.iter_content(65536):
            size += len(chunk)
        elapsed = time.time() - t0
        speed_mbps = (size * 8) / elapsed / 1_000_000
        result = f"下载 {size/1_000_000:.1f} MB，用时 {elapsed:.2f}s，速度约 {speed_mbps:.2f} Mbps"
    except Exception as e:
        raise RuntimeError(f"测速失败（请检查网络）: {e}")
    print(result)
    return result


def course():
    text = ("【python-office 学习资源】\n"
            "1. 50讲Python自动化办公: https://www.python-office.com/course/50-python-office.html\n"
            "2. 项目交流群: https://www.python4office.cn/wechat-group/\n"
            "3. 源代码: https://github.com/CoderWanFeng/python-office")
    print(text)
    return text
