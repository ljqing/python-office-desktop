# -*- coding: utf-8 -*-
"""执行引擎：把技能 id 路由到后端实现，捕获输出，返回统一结果。"""

from __future__ import annotations

import contextlib
import importlib
import io
import os
import sys
import traceback
from dataclasses import dataclass, field

from .registry import SKILL_BY_ID
from .schema import R_NONE, R_TEXT, R_FILE, R_FILES


@dataclass
class ExecutionResult:
    ok: bool
    skill_id: str
    text: str = ""            # 标准输出 / 文本结果
    files: list = field(default_factory=list)  # 生成的文件路径
    error: str = ""           # 错误信息
    elapsed: float = 0.0
    category: str = ""        # 所属分类，用于区分跨分类重名技能

    @property
    def result_type(self) -> str:
        from .registry import SKILLS
        s = None
        if self.category:
            s = next((x for x in SKILLS
                      if x.category == self.category and x.id == self.skill_id), None)
        if s is None:
            s = SKILL_BY_ID.get(self.skill_id)
        return s.result if s else R_NONE


# 分类 -> 实现模块
_MODULE_MAP = {
    "pdf": "app.impl.pdf_impl",
    "excel": "app.impl.excel_impl",
    "word": "app.impl.word_impl",
    "image": "app.impl.image_impl",
    "file": "app.impl.file_impl",
    "ppt": "app.impl.ppt_impl",
    "video": "app.impl.video_impl",
    "tools": "app.impl.tools_impl",
    "markdown": "app.impl.markdown_impl",
    "finance": "app.impl.finance_impl",
    "ocr": "app.impl.ocr_impl",
    "web": "app.impl.web_impl",
    "wechat": "app.impl.wechat_impl",
    "ruiming": "app.impl.ruiming_impl",
}


def _coerce(value, param):
    """把表单值转换为后端需要的类型。"""
    if value is None:
        value = param.widget_default()
    t = param.type
    try:
        if t == "int":
            return int(value)
        if t == "float":
            return float(value)
        if t == "bool":
            if isinstance(value, str):
                return value.lower() in ("1", "true", "yes", "on", "是")
            return bool(value)
        if t == "files":
            if isinstance(value, str):
                return [v.strip() for v in value.replace(";", ",").split(",") if v.strip()]
            return list(value)
    except (ValueError, TypeError):
        return value
    return value


def run_skill(skill_id: str, raw_params: dict, skill=None) -> ExecutionResult:
    """执行单个技能。raw_params 为表单原始值字典；skill 可指定 Skill 对象以消除重名歧义。"""
    import time
    skill = skill or SKILL_BY_ID.get(skill_id)
    if skill is None:
        return ExecutionResult(False, skill_id, error=f"未知技能: {skill_id}")

    # 组装参数：只传有值的参数，避免把空字符串传给后端导致异常
    kwargs = {}
    for p in skill.params:
        val = _coerce(raw_params.get(p.name), p)
        if val in ("", None, [], ()) and not p.required:
            # 对有默认值的参数，保留默认值
            if p.default is not None:
                kwargs[p.name] = val if val not in ("", None) else p.default
            continue
        kwargs[p.name] = val

    buf = io.StringIO()
    start = time.time()
    files: list = []
    error = ""
    ok = True

    try:
        module_name = _MODULE_MAP.get(skill.category)
        if not module_name:
            raise RuntimeError(f"分类 {skill.category} 没有实现模块")
        module = importlib.import_module(module_name)
        func_name = skill.handler.__name__ if skill.handler else skill_id
        func = getattr(module, func_name, None)
        if func is None:
            raise NotImplementedError(
                f"后端尚未实现: {module_name}.{func_name}")

        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
            ret = func(**kwargs)

        # 归一化返回值 -> 文件列表 / 文本
        if isinstance(ret, (list, tuple)):
            files = [str(x) for x in ret if x]
        elif isinstance(ret, str):
            if os.path.isfile(ret):
                files = [ret]
            else:
                # 避免重复：很多后端既 print 又 return 同一文本
                captured = buf.getvalue()
                if ret and ret.strip() not in captured:
                    buf.write(("\n" if captured else "") + ret)
        elif ret is not None:
            files = [str(ret)]

    except Exception:
        ok = False
        error = traceback.format_exc()
        buf.write("\n" + error)

    elapsed = time.time() - start
    return ExecutionResult(
        ok=ok, skill_id=skill_id, text=buf.getvalue(), files=files,
        error=error, elapsed=elapsed, category=skill.category,
    )
