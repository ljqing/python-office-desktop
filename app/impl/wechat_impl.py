# -*- coding: utf-8 -*-
"""微信自动化后端（7 项），基于 PyOfficeRobot。

这些功能会操作本机桌面微信窗口，需要 Windows + 已登录的微信客户端。
"""
from __future__ import annotations

from ._helpers import out_path, out_dir, ensure_suffix


def _robot():
    try:
        import PyOfficeRobot
        return PyOfficeRobot
    except ImportError:
        raise RuntimeError(
            "微信自动化需要 PyOfficeRobot 与本机桌面微信。\n"
            "请先: pip install PyOfficeRobot，登录桌面微信后再使用。"
        )


def send_message(who, message):
    _robot().chat.send_message(who=who, message=message)
    print(f"已发送消息给 {who}")


def send_message_by_time(who, message, time):
    _robot().chat.send_message_by_time(who=who, message=message, time=time)
    print(f"已设置定时消息给 {who} ({time})")


def chat_by_keywords(who, keywords):
    kws = [k.strip() for k in str(keywords).replace("，", ",").split(",") if k.strip()]
    _robot().chat.chat_by_keywords(who=who, keywords=kws)
    print(f"已启动关键词自动回复: {kws}")


def send_file(who, file):
    _robot().file.send_file(who=who, file=file)
    print(f"已发送文件给 {who}")


def group_send():
    _robot().group.send()
    print("群发已完成")


def receive_message(who="文件传输助手", txt="userMessage.txt", output_path=""):
    outdir = out_dir(output_path)
    txt = ensure_suffix(str(txt or "userMessage.txt"), ".txt")
    _robot().chat.receive_message(who=who, txt=txt, output_path=outdir)
    out = str(__import__("pathlib").Path(outdir) / txt)
    print(f"消息已保存到 {out}")
    return out


def chat_robot(who="文件传输助手"):
    _robot().chat.chat_robot(who=who)
    print(f"已启动智能聊天: {who}")
