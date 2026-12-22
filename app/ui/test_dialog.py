# -*- coding: utf-8 -*-
"""单元测试对话框：逐项执行 81 个功能并验证结果。"""
from __future__ import annotations

import threading

from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QDialog, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QCheckBox, QProgressBar, QTableWidget, QTableWidgetItem, QTextEdit,
    QHeaderView, QFileDialog, QMessageBox, QSplitter,
)

from ..core.registry import SKILLS, CATEGORIES
from ..core.unit_test import (
    run_all_tests, TestReport, STATUS_LABEL,
    STATUS_PENDING, STATUS_RUNNING, STATUS_PASSED, STATUS_FAILED, STATUS_SKIPPED,
)
from .theme import DARK_QSS

_STATUS_COLOR = {
    STATUS_PENDING: "#8b90a5",
    STATUS_RUNNING: "#6c7cff",
    STATUS_PASSED: "#6fcf97",
    STATUS_FAILED: "#ff6b6b",
    STATUS_SKIPPED: "#ffcc66",
}


class TestWorker(QThread):
    sig_progress = Signal(int, int, object)
    sig_done = Signal(object)

    def __init__(self, include_external: bool, cleanup: bool, parent=None):
        super().__init__(parent)
        self.include_external = include_external
        self.cleanup = cleanup
        self.cancel_event = threading.Event()

    def run(self):
        report = run_all_tests(
            include_external=self.include_external,
            cleanup=self.cleanup,
            cancel_event=self.cancel_event,
            progress_cb=lambda i, n, c: self.sig_progress.emit(i, n, c),
        )
        self.sig_done.emit(report)

    def stop(self):
        self.cancel_event.set()


class TestDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("testDialog")
        self.setWindowTitle("🧪 单元测试 · 81 项功能验证")
        self.resize(1040, 700)
        self.setMinimumSize(820, 540)
        self.worker = None
        self.report = None
        self._row_map = {}
        self._build_ui()
        self.setStyleSheet(DARK_QSS)
        self._populate_rows()

    def _build_ui(self):
        v = QVBoxLayout(self)
        v.setContentsMargins(14, 12, 14, 12)
        v.setSpacing(10)

        # 顶部说明
        head = QLabel("对全部 81 项功能自动准备测试文件并执行，校验运行结果、生成文件与格式可读性。测试仅在临时目录进行，不会修改你的文件。")
        head.setWordWrap(True)
        head.setObjectName("testHead")
        v.addWidget(head)

        # 控制条
        ctrl = QHBoxLayout()
        self.start_btn = QPushButton("▶  开始测试")
        self.start_btn.setObjectName("testStartBtn")
        self.start_btn.clicked.connect(self._on_start)
        self.stop_btn = QPushButton("■  停止")
        self.stop_btn.setEnabled(False)
        self.stop_btn.clicked.connect(self._on_stop)
        self.export_btn = QPushButton("💾 导出报告")
        self.export_btn.setEnabled(False)
        self.export_btn.clicked.connect(self._on_export)
        self.include_chk = QCheckBox("尝试执行需外部依赖的功能")
        self.include_chk.setToolTip("包含云密钥、微信自动化、Office COM、可选库等；可能失败或耗时较长")
        self.cleanup_chk = QCheckBox("测试后清理临时文件")
        self.cleanup_chk.setChecked(True)
        ctrl.addWidget(self.start_btn)
        ctrl.addWidget(self.stop_btn)
        ctrl.addWidget(self.export_btn)
        ctrl.addStretch(1)
        ctrl.addWidget(self.include_chk)
        ctrl.addWidget(self.cleanup_chk)
        v.addLayout(ctrl)

        # 进度
        self.progress = QProgressBar()
        self.progress.setObjectName("testProgress")
        self.progress.setRange(0, len(SKILLS))
        self.progress.setValue(0)
        self.progress.setTextVisible(True)
        self.progress.setFormat("0 / 81")
        v.addWidget(self.progress)
        self.summary = QLabel("总计 81 项 | 通过 0 | 失败 0 | 跳过 0 | 待执行 81")
        self.summary.setObjectName("testSummary")
        v.addWidget(self.summary)

        # 结果表格 + 详情
        split = QSplitter(Qt.Orientation.Vertical)
        self.table = QTableWidget(0, 5)
        self.table.setObjectName("testTable")
        self.table.setHorizontalHeaderLabels(["分类", "功能", "状态", "耗时", "结果说明"])
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setAlternatingRowColors(True)
        hh = self.table.horizontalHeader()
        hh.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        hh.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        hh.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        hh.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        hh.setSectionResizeMode(4, QHeaderView.ResizeMode.Stretch)
        self.table.itemSelectionChanged.connect(self._on_select_row)
        split.addWidget(self.table)

        self.detail = QTextEdit()
        self.detail.setObjectName("testDetail")
        self.detail.setReadOnly(True)
        self.detail.setPlaceholderText("点击上方任意一行，查看该项功能的完整运行日志…")
        split.addWidget(self.detail)
        split.setSizes([440, 160])
        v.addWidget(split, 1)

    def _populate_rows(self):
        cat_names = {c.key: c.name for c in CATEGORIES}
        self.table.setRowCount(len(SKILLS))
        self._row_map = {}
        for i, s in enumerate(SKILLS):
            key = (s.category, s.id)
            self._row_map[key] = i
            self.table.setItem(i, 0, QTableWidgetItem(cat_names.get(s.category, s.category)))
            self.table.setItem(i, 1, QTableWidgetItem(s.name))
            st = QTableWidgetItem(STATUS_LABEL[STATUS_PENDING])
            st.setForeground(QColor(_STATUS_COLOR[STATUS_PENDING]))
            self.table.setItem(i, 2, st)
            self.table.setItem(i, 3, QTableWidgetItem(""))
            self.table.setItem(i, 4, QTableWidgetItem(""))
        self._cases = {}
        self._row_cases = {}

    def _on_start(self):
        if self.worker and self.worker.isRunning():
            return
        self._populate_rows()
        self.report = None
        self.export_btn.setEnabled(False)
        self.start_btn.setEnabled(False)
        self.stop_btn.setEnabled(True)
        self.progress.setValue(0)
        self.detail.clear()
        self.worker = TestWorker(self.include_chk.isChecked(), self.cleanup_chk.isChecked(), self)
        self.worker.sig_progress.connect(self._on_progress)
        self.worker.sig_done.connect(self._on_done)
        self.worker.start()

    def _on_stop(self):
        if self.worker and self.worker.isRunning():
            self.worker.stop()
            self.stop_btn.setEnabled(False)
            self.stop_btn.setText("停止中…")

    def _on_progress(self, index, total, case):
        row = self._row_map.get((case.category, case.skill_id))
        if row is None:
            return
        self._cases[(case.category, case.skill_id)] = case
        self._row_cases[row] = case
        st_item = self.table.item(row, 2)
        st_item.setText(STATUS_LABEL[case.status])
        st_item.setForeground(QColor(_STATUS_COLOR.get(case.status, "#8b90a5")))
        self.table.item(row, 3).setText(f"{case.elapsed:.2f}s" if case.elapsed else "")
        self.table.item(row, 4).setText(case.message)
        self.table.scrollToItem(self.table.item(row, 1))
        counts = {}
        for c in self._cases.values():
            counts[c.status] = counts.get(c.status, 0) + 1
        done = len(self._cases)
        passed, failed, skipped = counts.get(STATUS_PASSED, 0), counts.get(STATUS_FAILED, 0), counts.get(STATUS_SKIPPED, 0)
        self.progress.setMaximum(total)
        self.progress.setValue(done)
        self.progress.setFormat(f"{done} / {total}")
        self.summary.setText(
            f"总计 {total} 项 | ✓ 通过 {passed} | ✗ 失败 {failed} | ○ 跳过 {skipped} | 待执行 {total - done}"
        )

    def _on_done(self, report: TestReport):
        self.report = report
        for i, c in enumerate(report.cases):
            self._row_cases[i] = c
        self.start_btn.setEnabled(True)
        self.stop_btn.setEnabled(False)
        self.stop_btn.setText("■  停止")
        self.export_btn.setEnabled(True)
        self.progress.setValue(len(report.cases))
        self.progress.setFormat(f"{len(report.cases)} / {len(SKILLS)}")
        self.summary.setText(
            f"总计 {len(report.cases)} 项 | ✓ 通过 {report.passed} | ✗ 失败 {report.failed} | "
            f"○ 跳过 {report.skipped} | 耗时 {report.duration:.1f}s"
        )

    def _on_select_row(self):
        rows = self.table.selectionModel().selectedRows()
        if not rows:
            return
        row = rows[0].row()
        c = self._row_cases.get(row)
        if not c:
            return
        text = f"【{c.category_name} / {c.skill_name}】\n状态：{STATUS_LABEL[c.status]}\n"
        text += f"说明：{c.message}\n耗时：{c.elapsed:.2f}s\n"
        if c.files:
            text += "生成文件：\n" + "\n".join("  " + f for f in c.files) + "\n"
        if c.log:
            text += "\n--- 运行日志 ---\n" + c.log
        self.detail.setPlainText(text)

    def _on_export(self):
        if not self.report:
            return
        from datetime import datetime
        default = f"unit_test_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
        path, _ = QFileDialog.getSaveFileName(self, "保存测试报告", default, "文本文件 (*.txt)")
        if not path:
            return
        try:
            with open(path, "w", encoding="utf-8") as f:
                f.write(self.report.to_text())
            QMessageBox.information(self, "导出成功", f"测试报告已保存：\n{path}")
        except Exception as e:
            QMessageBox.warning(self, "导出失败", str(e))

    def closeEvent(self, event):
        if self.worker and self.worker.isRunning():
            self.worker.stop()
        super().closeEvent(event)
