# -*- coding: utf-8 -*-
"""python-office 桌面版 —— 程序入口。"""
from __future__ import annotations

import sys
import traceback


def main():
    try:
        from PySide6.QtWidgets import QApplication
        from PySide6.QtCore import Qt
        from app.ui.main_window import MainWindow

        # 高 DPI 支持
        try:
            QApplication.setHighDpiScaleFactorRoundingPolicy(
                Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)
        except Exception:
            pass

        app = QApplication(sys.argv)
        app.setApplicationName("python-office-desktop")
        app.setStyle("Fusion")

        # 设置窗口图标（兼容源码与 PyInstaller 打包两种模式）
        import os
        base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
        icon_path = os.path.join(base, "assets", "icon.png")
        if os.path.exists(icon_path):
            from PySide6.QtGui import QIcon
            app.setWindowIcon(QIcon(icon_path))

        window = MainWindow()
        window.show()
        sys.exit(app.exec())

    except Exception:
        err = traceback.format_exc()
        # 尽量弹出错误窗口
        try:
            from PySide6.QtWidgets import QMessageBox, QApplication
            app = QApplication.instance() or QApplication(sys.argv)
            QMessageBox.critical(None, "启动失败", err)
        except Exception:
            print(err)
        sys.exit(1)


if __name__ == "__main__":
    main()
