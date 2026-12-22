# -*- coding: utf-8 -*-
"""后台执行线程：避免阻塞 UI。"""
from __future__ import annotations

from PySide6.QtCore import QThread, Signal

from ..core.engine import run_skill


class SkillWorker(QThread):
    finished = Signal(object)   # ExecutionResult
    progress = Signal(str)

    def __init__(self, skill_id, params, parent=None, skill=None):
        super().__init__(parent)
        self.skill_id = skill_id
        self.params = params
        self.skill = skill

    def run(self):
        self.progress.emit("正在执行，请稍候…")
        result = run_skill(self.skill_id, self.params, skill=self.skill)
        self.finished.emit(result)
