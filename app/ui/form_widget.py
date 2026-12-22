# -*- coding: utf-8 -*-
"""动态表单：根据 Param schema 自动生成控件并收集值。"""
from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QTextEdit,
    QSpinBox, QDoubleSpinBox, QComboBox, QCheckBox, QPushButton,
    QFileDialog, QColorDialog,
)

from ..core.schema import (
    Param, T_FILE, T_FILES, T_DIR, T_SAVE, T_TEXT, T_MULTILINE, T_INT,
    T_FLOAT, T_BOOL, T_CHOICE, T_PASSWORD, T_COLOR,
)


class Field:
    """封装一个参数控件。"""

    def __init__(self, param: Param):
        self.param = param
        self.widget = None
        self.browse = None
        self._build()

    def _build(self):
        p = self.param
        t = p.type
        if t == T_MULTILINE:
            self.widget = QTextEdit()
            self.widget.setPlainText(str(p.widget_default() or ""))
            self.widget.setFixedHeight(90)
        elif t == T_INT:
            self.widget = QSpinBox()
            self.widget.setRange(int(p.min) if p.min is not None else -999999,
                                 int(p.max) if p.max is not None else 999999)
            self.widget.setValue(int(p.widget_default() or 0))
        elif t == T_FLOAT:
            self.widget = QDoubleSpinBox()
            self.widget.setDecimals(4)
            self.widget.setRange(float(p.min) if p.min is not None else -1e9,
                                 float(p.max) if p.max is not None else 1e9)
            self.widget.setValue(float(p.widget_default() or 0))
        elif t == T_BOOL:
            self.widget = QCheckBox()
            self.widget.setChecked(bool(p.widget_default()))
        elif t == T_CHOICE:
            self.widget = QComboBox()
            for val, label in p.choices:
                self.widget.addItem(label, val)
            default = p.widget_default()
            idx = self.widget.findData(default)
            if idx >= 0:
                self.widget.setCurrentIndex(idx)
        elif t in (T_FILE, T_FILES, T_DIR, T_SAVE, T_COLOR):
            self.widget = QLineEdit(str(p.widget_default() or ""))
            self.browse = QPushButton("浏览…" if t != T_COLOR else "选择颜色")
            self.browse.setObjectName("browseBtn")
            self.browse.clicked.connect(self._on_browse)
        elif t == T_PASSWORD:
            self.widget = QLineEdit(str(p.widget_default() or ""))
            self.widget.setEchoMode(QLineEdit.EchoMode.Password)
        else:  # T_TEXT
            self.widget = QLineEdit(str(p.widget_default() or ""))

    def _on_browse(self):
        p = self.param
        t = p.type
        if t == T_FILE:
            path, _ = QFileDialog.getOpenFileName(None, "选择文件", "", p.file_filter or "所有文件 (*)")
            if path:
                self.widget.setText(path)
        elif t == T_FILES:
            paths, _ = QFileDialog.getOpenFileNames(None, "选择文件(可多选)", "", p.file_filter or "所有文件 (*)")
            if paths:
                self.widget.setText("; ".join(paths))
        elif t == T_DIR:
            path = QFileDialog.getExistingDirectory(None, "选择目录", "")
            if path:
                self.widget.setText(path)
        elif t == T_SAVE:
            path, _ = QFileDialog.getSaveFileName(None, "保存为", str(p.widget_default() or ""),
                                                   p.file_filter or "所有文件 (*)")
            if path:
                self.widget.setText(path)
        elif t == T_COLOR:
            from PySide6.QtGui import QColor
            color = QColorDialog.getColor(QColor(str(p.widget_default() or "#eaeaea")))
            if color.isValid():
                self.widget.setText(color.name())

    def value(self):
        p = self.param
        t = p.type
        if t == T_MULTILINE:
            return self.widget.toPlainText()
        if t == T_INT:
            return self.widget.value()
        if t == T_FLOAT:
            return self.widget.value()
        if t == T_BOOL:
            return self.widget.isChecked()
        if t == T_CHOICE:
            return self.widget.currentData()
        return self.widget.text()


class DynamicForm(QWidget):
    """根据 skill 参数生成完整表单。"""

    def __init__(self, skill, parent=None):
        super().__init__(parent)
        self.skill = skill
        self.fields: dict[str, Field] = {}
        self._build()

    def _build(self):
        from PySide6.QtWidgets import QSizePolicy
        root = QVBoxLayout(self)
        root.setContentsMargins(16, 14, 16, 14)
        root.setSpacing(8)
        root.setAlignment(Qt.AlignmentFlag.AlignTop)

        for p in self.skill.params:
            lbl = QLabel(p.label + (" *" if p.required else ""))
            lbl.setObjectName("fieldLabel")
            root.addWidget(lbl)
            field = Field(p)
            self.fields[p.name] = field
            if field.browse:
                row = QHBoxLayout()
                row.setSpacing(6)
                row.addWidget(field.widget, 1)
                row.addWidget(field.browse)
                root.addLayout(row)
            else:
                root.addWidget(field.widget)
            if p.help:
                h = QLabel(p.help)
                h.setObjectName("fieldHelp")
                h.setWordWrap(True)
                root.addWidget(h)

    def collect(self) -> dict:
        return {name: field.value() for name, field in self.fields.items()}
