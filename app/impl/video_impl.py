# -*- coding: utf-8 -*-
"""视频处理后端（5 项），基于 moviepy / 腾讯云 ASR。"""
from __future__ import annotations

import os
from pathlib import Path

from ._helpers import ensure_dir, out_path, desktop_dir, out_dir, out_file, ensure_suffix


def _moviepy():
    try:
        from moviepy import VideoFileClip, AudioFileClip, TextClip, CompositeVideoClip, concatenate_videoclips
        return dict(VideoFileClip=VideoFileClip, AudioFileClip=AudioFileClip,
                    TextClip=TextClip, CompositeVideoClip=CompositeVideoClip,
                    concatenate_videoclips=concatenate_videoclips, modern=True)
    except ImportError:
        from moviepy.editor import VideoFileClip, AudioFileClip, TextClip, CompositeVideoClip, concatenate_videoclips
        return dict(VideoFileClip=VideoFileClip, AudioFileClip=AudioFileClip,
                    TextClip=TextClip, CompositeVideoClip=CompositeVideoClip,
                    concatenate_videoclips=concatenate_videoclips, modern=False)


def video2mp3(path, mp3_name="", output_path=""):
    mp = _moviepy()
    outdir = out_dir(output_path)
    os.makedirs(outdir, exist_ok=True)
    name = mp3_name or (Path(path).stem + ".mp3")
    name = ensure_suffix(name, ".mp3")
    out = os.path.join(outdir, name)
    clip = mp["VideoFileClip"](path)
    clip.audio.write_audiofile(out)
    clip.close()
    print(f"已提取音频 -> {out}")
    return out


def audio2txt(audio_path, appid, secret_id, secret_key):
    """腾讯云一句话识别 / 录音文件识别。"""
    import base64, hashlib, hmac, json, time, datetime, requests
    if not all([appid, secret_id, secret_key]):
        raise ValueError("缺少腾讯云 ASR 凭证")
    # 使用腾讯云录音文件识别 (ASR) 一句话接口示例
    endpoint = "asr.tencentcloudapi.com"
    service = "asr"
    version = "2019-06-14"
    action = "SentenceRecognition"
    payload = {
        "EngSerViceType": "16k_zh",
        "SourceType": 1,
        "Data": base64.b64encode(open(audio_path, "rb").read()).decode(),
        "VoiceFormat": Path(audio_path).suffix.lstrip(".") or "wav",
    }
    body = json.dumps(payload)
    ts = int(time.time())
    date = datetime.datetime.utcfromtimestamp(ts).strftime("%Y-%m-%d")
    # 简化的 TC3 签名
    def sign(key, msg):
        return hmac.new(key, msg.encode(), hashlib.sha256).digest()
    secret_date = sign(("TC3" + secret_key).encode(), date)
    secret_service = sign(secret_date, service)
    secret_signing = sign(secret_service, "tc3_request")
    string_to_sign = "\n".join([
        "TC3-HMAC-SHA256", str(ts), f"{date}/{service}/tc3_request",
        hashlib.sha256(body.encode()).hexdigest(),
    ])
    signature = hmac.new(secret_signing, string_to_sign.encode(), hashlib.sha256).hexdigest()
    headers = {
        "Authorization": f"TC3-HMAC-SHA256 Credential={secret_id}/{date}/{service}/tc3_request, "
                         f"SignedHeaders=content-type;host, Signature={signature}",
        "Content-Type": "application/json; charset=utf-8",
        "Host": endpoint, "X-TC-Action": action, "X-TC-Timestamp": str(ts),
        "X-TC-Version": version,
    }
    try:
        resp = requests.post(f"https://{endpoint}", data=body, headers=headers, timeout=30).json()
    except Exception as e:
        raise RuntimeError(f"请求失败: {e}")
    result = resp.get("Response", {})
    if "Error" in result:
        raise RuntimeError(f"腾讯云错误: {result['Error'].get('Message')}")
    text = result.get("Result", "")
    print(f"识别结果: {text}")
    return text


def mark2video(video_path, output_path="", output_name="mark2video.mp4",
               mark_str="www.python-office.com", font_size=28, font_color="white"):
    mp = _moviepy()
    outdir = out_dir(output_path)
    os.makedirs(outdir, exist_ok=True)
    out = os.path.join(outdir, ensure_suffix(str(output_name or "mark2video.mp4"), ".mp4"))
    clip = mp["VideoFileClip"](video_path)
    try:
        txt = mp["TextClip"](txt=str(mark_str), fontsize=int(font_size),
                             color=font_color, size=clip.size)
        txt = txt.with_duration(clip.duration).with_position(("center", "bottom")) \
            if mp["modern"] else txt.set_duration(clip.duration).set_position(("center", "bottom"))
        composed = mp["CompositeVideoClip"]([clip, txt])
        composed.write_videofile(out, codec="libx264", audio_codec="aac")
    except TypeError:
        # moviepy v1 TextClip 参数不同
        txt = mp["TextClip"](str(mark_str), fontsize=int(font_size),
                             color=font_color, size=clip.size, method="label")
        txt = txt.set_duration(clip.duration).set_position(("center", "bottom"))
        composed = mp["CompositeVideoClip"]([clip, txt])
        composed.write_videofile(out, codec="libx264", audio_codec="aac")
    finally:
        clip.close()
    print(f"已添加水印 -> {out}")
    return out


def txt2mp3(content="", file="", mp3="", speak=False):
    import pyttsx3
    mp3 = out_file(mp3, "speech.mp3", ".mp3")
    text = content or ""
    if file and os.path.isfile(file):
        text = open(file, "r", encoding="utf-8", errors="ignore").read()
    if not text.strip():
        raise ValueError("文本为空")
    engine = pyttsx3.init()
    ensure_dir(mp3)
    engine.save_to_file(text, mp3)
    engine.runAndWait()
    if speak:
        engine.say(text)
        engine.runAndWait()
    print(f"语音已生成 -> {mp3}")
    return mp3


def video_edit(operation="cut_video", input_video="", input_video2="", audio_file="",
               start=0.0, end=10.0, output_file=""):
    mp = _moviepy()
    output_file = out_file(output_file, "edited.mp4", ".mp4")
    ensure_dir(output_file)
    if operation == "cut_video":
        clip = mp["VideoFileClip"](input_video).subclipped(float(start), float(end)) \
            if mp["modern"] else mp["VideoFileClip"](input_video).subclip(float(start), float(end))
        clip.write_videofile(output_file, codec="libx264", audio_codec="aac")
        clip.close()
    elif operation == "crop_video":
        clip = mp["VideoFileClip"](input_video)
        w, h = clip.size
        cropped = clip.cropped(x_center=w/2, y_center=h/2, width=w*0.75, height=h*0.75)
        cropped.write_videofile(output_file, codec="libx264", audio_codec="aac")
        clip.close()
    elif operation == "concat_videos":
        c1 = mp["VideoFileClip"](input_video)
        c2 = mp["VideoFileClip"](input_video2)
        combined = mp["concatenate_videoclips"]([c1, c2])
        combined.write_videofile(output_file, codec="libx264", audio_codec="aac")
        c1.close(); c2.close()
    elif operation == "add_audio_to_video":
        clip = mp["VideoFileClip"](input_video)
        audio = mp["AudioFileClip"](audio_file)
        clip = clip.with_audio(audio) if mp["modern"] else clip.set_audio(audio)
        clip.write_videofile(output_file, codec="libx264", audio_codec="aac")
        clip.close()
    else:
        raise ValueError(f"未知操作: {operation}")
    print(f"剪辑完成 -> {output_file}")
    return output_file
