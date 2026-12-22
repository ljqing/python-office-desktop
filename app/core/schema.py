# -*- coding: utf-8 -*-
"""声明式参数与技能模型。

整个桌面应用由这份 schema 驱动：注册表描述每个技能的入口与参数，
UI 根据参数类型动态生成表单，执行引擎根据入口名路由到后端实现。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Optional


# 参数类型常量
T_FILE = "file"          # 单个文件
T_FILES = "files"        # 多个文件
T_DIR = "dir"            # 目录
T_SAVE = "save"          # 保存文件路径
T_TEXT = "text"          # 单行文本
T_MULTILINE = "multiline"  # 多行文本
T_INT = "int"
T_FLOAT = "float"
T_BOOL = "bool"
T_CHOICE = "choice"
T_PASSWORD = "password"  # 密码/密钥输入
T_COLOR = "color"

# 结果展示类型
R_NONE = "none"          # 无返回值，仅日志
R_TEXT = "text"          # 文本结果
R_FILE = "file"          # 生成文件，可打开
R_FILES = "files"        # 生成多个文件


@dataclass
class Param:
    name: str                 # 后端函数形参名 / 字典键
    label: str                # 中文显示名
    type: str = T_TEXT
    default: Any = None
    required: bool = False
    help: str = ""
    choices: list = field(default_factory=list)   # T_CHOICE 选项 [(value, label), ...]
    file_filter: str = ""     # 文件对话框过滤器
    min: Optional[float] = None
    max: Optional[float] = None

    def widget_default(self) -> Any:
        """返回适合控件的默认值。"""
        if self.default is not None:
            return self.default
        return {
            T_FILE: "", T_FILES: [], T_DIR: "", T_SAVE: "",
            T_TEXT: "", T_MULTILINE: "", T_INT: 0, T_FLOAT: 0.0,
            T_BOOL: False, T_CHOICE: (self.choices[0][0] if self.choices else ""),
            T_PASSWORD: "", T_COLOR: "#eaeaea",
        }.get(self.type, "")


@dataclass
class Skill:
    id: str                   # 唯一标识 (= 上游函数名)
    name: str                 # 中文名
    category: str             # 分类 key
    description: str = ""
    params: list = field(default_factory=list)   # List[Param]
    result: str = R_NONE
    cloud: bool = False       # 是否需要云端密钥
    note: str = ""            # 环境/依赖提示
    handler: Optional[Callable] = None  # 执行函数，缺省按 id 路由
    tags: list = field(default_factory=list)


@dataclass
class Category:
    key: str
    name: str
    icon: str = ""
    description: str = ""
