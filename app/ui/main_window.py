# -*- coding: utf-8 -*-
"""主窗口：分类导航 + 技能列表 + 动态表单 + 日志。"""
from __future__ import annotations

import os
import sys
import webbrowser

from PySide6.QtCore import Qt, QSize
from PySide6.QtGui import QFont, QIcon, QAction
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QSplitter, QVBoxLayout, QHBoxLayout,
    QLabel, QLineEdit, QListWidget, QListWidgetItem, QPushButton,
    QTextEdit, QScrollArea, QFrame, QStatusBar, QMessageBox, QFileDialog,
    QAbstractItemView,
)

from .. import __version__
from ..core.registry import CATEGORIES, SKILLS_BY_CATEGORY, SKILL_BY_ID, SKILLS
from ..core.schema import R_FILE, R_FILES, R_TEXT
from .theme import DARK_QSS
from .form_widget import DynamicForm
from .worker import SkillWorker
from .test_dialog import TestDialog


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(f"python-office 桌面版 v{__version__}")
        self.resize(1440, 900)
        self.setMinimumSize(1100, 700)
        self.current_skill = None
        self.worker = None
        self._last_files = []

        self._build_ui()
        self.setStyleSheet(DARK_QSS)
        self._select_category(0)

    # ---------------- UI 构建 ----------------
    def _build_ui(self):
        root = QWidget()
        root.setObjectName("root")
        self.setCentralWidget(root)
        main_layout = QVBoxLayout(root)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # 顶部栏
        topbar = QFrame()
        topbar.setObjectName("topbar")
        topbar.setFixedHeight(58)
        tl = QHBoxLayout(topbar)
        tl.setContentsMargins(16, 4, 16, 4)
        title = QLabel("⚡ python-office 桌面版")
        title.setObjectName("appTitle")
        sub = QLabel("自动化办公 · 一行代码搞定 · 81 项技能")
        sub.setObjectName("appSub")
        self.search = QLineEdit()
        self.search.setObjectName("search")
        self.search.setPlaceholderText("🔍 搜索技能名称或功能…")
        self.search.setFixedWidth(280)
        self.search.textChanged.connect(self._on_search)
        cnt = QLabel(f"共 {len(SKILLS)} 项")
        cnt.setObjectName("skillCount")
        test_btn = QPushButton("🧪 单元测试")
        test_btn.setObjectName("testBtn")
        test_btn.setToolTip("对全部 81 项功能自动执行并验证结果")
        test_btn.clicked.connect(self._open_unit_test)
        tl.addWidget(title)
        tl.addWidget(sub)
        tl.addStretch(1)
        tl.addWidget(self.search)
        tl.addWidget(cnt)
        tl.addWidget(test_btn)

        # 分割器：左分类 | 中技能 | 右表单
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setChildrenCollapsible(False)

        # 左：分类
        sidebar = QWidget()
        sidebar.setObjectName("sidebar")
        sl = QVBoxLayout(sidebar)
        sl.setContentsMargins(0, 8, 0, 8)
        sl.setSpacing(4)
        side_title = QLabel("  功能分类")
        side_title.setObjectName("sectionLabel")
        sl.addWidget(side_title)
        self.cat_list = QListWidget()
        self.cat_list.setObjectName("categoryList")
        self.cat_list.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        for cat in CATEGORIES:
            item = QListWidgetItem(f"{cat.icon}  {cat.name}")
            item.setData(Qt.ItemDataRole.UserRole, cat.key)
            self.cat_list.addItem(item)
        self.cat_list.currentRowChanged.connect(self._select_category)
        sl.addWidget(self.cat_list)
        sidebar.setMinimumWidth(190)
        sidebar.setMaximumWidth(230)

        # 中：技能列表
        mid = QWidget()
        mid.setObjectName("skillListPanel")
        ml = QVBoxLayout(mid)
        ml.setContentsMargins(8, 12, 8, 8)
        self.cat_title = QLabel()
        self.cat_title.setObjectName("categoryTitle")
        self.cat_desc = QLabel()
        self.cat_desc.setObjectName("categoryDesc")
        self.skill_list = QListWidget()
        self.skill_list.setObjectName("skillList")
        self.skill_list.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.skill_list.currentRowChanged.connect(self._select_skill)
        ml.addWidget(self.cat_title)
        ml.addWidget(self.cat_desc)
        ml.addWidget(self.skill_list, 1)
        mid.setMinimumWidth(260)
        mid.setMaximumWidth(360)

        # 右：表单 + 日志
        right = QWidget()
        right.setObjectName("formPanel")
        outer = QVBoxLayout(right)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        form_scroll = QScrollArea()
        form_scroll.setObjectName("formScroll")
        form_scroll.setWidgetResizable(True)
        self.form_container = QWidget()
        self.form_container.setObjectName("formContainer")
        self.form_layout = QVBoxLayout(self.form_container)
        self.form_layout.setContentsMargins(0, 0, 0, 0)
        self.form_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        form_scroll.setWidget(self.form_container)

        # 日志面板
        logpanel = QWidget()
        logpanel.setObjectName("logPanel")
        logpanel.setFixedHeight(190)
        lp = QVBoxLayout(logpanel)
        lp.setContentsMargins(10, 6, 10, 6)
        logheader = QHBoxLayout()
        logtitle = QLabel("运行日志 / 结果")
        logtitle.setObjectName("logTitle")
        self.open_btn = QPushButton("打开结果文件")
        self.open_btn.setEnabled(False)
        self.open_btn.clicked.connect(self._open_last_files)
        self.clear_btn = QPushButton("清空")
        self.clear_btn.clicked.connect(lambda: self.log.clear())
        logheader.addWidget(logtitle)
        logheader.addStretch(1)
        logheader.addWidget(self.open_btn)
        logheader.addWidget(self.clear_btn)
        lp.addLayout(logheader)
        self.log = QTextEdit()
        self.log.setObjectName("logOutput")
        self.log.setReadOnly(True)
        lp.addWidget(self.log)

        right_splitter = QSplitter(Qt.Orientation.Vertical)
        right_splitter.addWidget(form_scroll)
        right_splitter.addWidget(logpanel)
        right_splitter.setSizes([560, 190])
        outer.addWidget(right_splitter)

        splitter.addWidget(sidebar)
        splitter.addWidget(mid)
        splitter.addWidget(right)
        splitter.setSizes([200, 300, 900])

        main_layout.addWidget(topbar)
        main_layout.addWidget(splitter, 1)

        # 状态栏
        self.status = QStatusBar()
        self.setStatusBar(self.status)
        self.status.showMessage("就绪 · 选择一个技能开始")

        # 菜单
        self._build_menu()

    def _build_menu(self):
        m = self.menuBar()
        help_menu = m.addMenu("帮助")
        about_action = QAction("关于", self)
        about_action.triggered.connect(self._show_about)
        help_menu.addAction(about_action)
        credits = QAction("项目主页", self)
        credits.triggered.connect(lambda: webbrowser.open("https://github.com/CoderWanFeng/python-office"))
        help_menu.addAction(credits)

    # ---------------- 交互逻辑 ----------------
    def _select_category(self, row):
        if row < 0 or row >= len(CATEGORIES):
            return
        cat = CATEGORIES[row]
        self.cat_title.setText(f"{cat.icon}  {cat.name}")
        self.cat_desc.setText(cat.description)
        self._render_skills(SKILLS_BY_CATEGORY.get(cat.key, []))

    def _render_skills(self, skills):
        self.skill_list.clear()
        for s in skills:
            text = s.name
            if s.cloud:
                text += "  ☁"
            item = QListWidgetItem(text)
            item.setData(Qt.ItemDataRole.UserRole, s)
            item.setToolTip(f"{s.name}\n{s.description}")
            self.skill_list.addItem(item)
        if skills:
            self.skill_list.setCurrentRow(0)
        else:
            self._clear_form()

    def _on_search(self, text):
        text = text.strip().lower()
        if not text:
            self._select_category(self.cat_list.currentRow())
            return
        results = [s for s in SKILLS
                   if text in s.name.lower() or text in s.id.lower()
                   or text in s.description.lower()]
        self.cat_title.setText(f"🔍 搜索结果（{len(results)}）")
        self.cat_desc.setText("输入关键词过滤全部 81 项技能")
        self.skill_list.clear()
        for s in results:
            item = QListWidgetItem(s.name + ("  ☁" if s.cloud else ""))
            item.setData(Qt.ItemDataRole.UserRole, s)
            item.setToolTip(s.description)
            self.skill_list.addItem(item)
        if results:
            self.skill_list.setCurrentRow(0)

    def _select_skill(self, row):
        item = self.skill_list.item(row)
        if not item:
            self._clear_form()
            return
        self.current_skill = item.data(Qt.ItemDataRole.UserRole)
        self._render_form()

    def _clear_form(self):
        while self.form_layout.count():
            child = self.form_layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()
        self.current_skill = None

    def _render_form(self):
        while self.form_layout.count():
            child = self.form_layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()
        s = self.current_skill
        if not s:
            return

        title = QLabel(s.name)
        title.setObjectName("formTitle")
        self.form_layout.addWidget(title)

        desc = QLabel(s.description)
        desc.setObjectName("formDesc")
        desc.setWordWrap(True)
        self.form_layout.addWidget(desc)

        badges = QHBoxLayout()
        if s.cloud:
            b = QLabel("☁ 需联网/密钥")
            b.setObjectName("cloudBadge")
            badges.addWidget(b)
        if s.note:
            n = QLabel("ℹ " + s.note)
            n.setObjectName("noteBadge")
            n.setWordWrap(True)
            badges.addWidget(n, 1)
        if badges.count():
            self.form_layout.addLayout(badges)

        self.dynamic_form = DynamicForm(s)
        self.form_layout.addWidget(self.dynamic_form)

        run_btn = QPushButton("▶  运行")
        run_btn.setObjectName("runBtn")
        run_btn.setFixedHeight(42)
        run_btn.clicked.connect(self._on_run)
        self.run_btn = run_btn
        self.form_layout.addWidget(run_btn)

        self.form_layout.addStretch(1)

    def _on_run(self):
        if not self.current_skill:
            return
        if self.worker and self.worker.isRunning():
            QMessageBox.information(self, "提示", "请等待当前任务完成")
            return
        params = self.dynamic_form.collect()

        # 必填校验
        for p in self.current_skill.params:
            if p.required:
                v = params.get(p.name)
                if v in ("", None, [], ()):
                    QMessageBox.warning(self, "缺少必填项", f"请填写：{p.label}")
                    return

        self.log.append(f"\n===== 运行：{self.current_skill.name} =====")
        self.run_btn.setEnabled(False)
        self.status.showMessage("执行中…")
        self.worker = SkillWorker(self.current_skill.id, params, self, skill=self.current_skill)
        self.worker.finished.connect(self._on_finished)
        self.worker.start()

    def _open_unit_test(self):
        dlg = TestDialog(self)
        dlg.exec()

    def _on_finished(self, result):
        self.run_btn.setEnabled(True)
        if result.text:
            self.log.append(result.text.rstrip())
        if result.ok:
            self.status.showMessage(f"✓ 完成，用时 {result.elapsed:.2f}s")
            self.log.append(f"<font color='#6fcf97'>✓ 执行成功（{result.elapsed:.2f}s）</font>")
            self._last_files = [f for f in result.files if f and os.path.exists(f)]
            self.open_btn.setEnabled(bool(self._last_files))
            if result.result_type == R_FILE and not self._last_files:
                QMessageBox.information(self, "完成", "任务已完成（无生成文件，请查看日志）")
        else:
            self.status.showMessage("✗ 执行失败")
            self.log.append("<font color='#ff6b6b'>✗ 执行失败，详见日志</font>")
            QMessageBox.warning(self, "执行失败", result.error or "未知错误")

    def _open_last_files(self):
        if not self._last_files:
            return
        # 打开第一个文件所在目录并选中
        first = self._last_files[0]
        folder = os.path.dirname(first)
        if os.path.isdir(folder):
            if sys.platform == "win32":
                os.startfile(folder)
            elif sys.platform == "darwin":
                os.system(f'open "{folder}"')
            else:
                os.system(f'xdg-open "{folder}"')

    def _show_about(self):
        QMessageBox.about(
            self, "关于",
            f"<h2>⚡ python-office 桌面版 v{__version__}</h2>"
            "<p>基于开源项目 python-office 全部 81 项功能重新实现的跨平台桌面客户端。</p>"
            "<p>覆盖 PDF / Excel / Word / 图片 / 文件 / PPT / 视频 / 工具 / "
            "OCR / 微信自动化等 14 大分类。</p>"
            "<p>原项目：<a href='https://github.com/CoderWanFeng/python-office'>"
            "github.com/CoderWanFeng/python-office</a></p>",
        )
