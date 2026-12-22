# -*- coding: utf-8 -*-
"""应用主题样式（深色 + 现代感）。"""

DARK_QSS = r"""
* { font-family: "Microsoft YaHei UI", "Microsoft YaHei", "PingFang SC", sans-serif; }

QWidget#root { background: #12141a; }

/* 顶部标题栏 */
QFrame#topbar { background: #1c1f2b; border-bottom: 1px solid #2a2e3d; }
QLabel#appTitle { color: #ffffff; font-size: 18px; font-weight: bold; padding: 6px 14px; }
QLabel#appSub { color: #8b90a5; font-size: 11px; padding: 0px 14px; }
QLabel#skillCount { color: #7c83ff; font-size: 11px; font-weight: bold; }

/* 搜索框 */
QLineEdit#search { background: #222636; border: 1px solid #333850; border-radius: 8px;
                   color: #e6e8f0; padding: 7px 12px; font-size: 12px; selection-background-color: #5b6cff; }
QLineEdit#search:focus { border: 1px solid #6c7cff; }

/* 左侧分类 */
QWidget#sidebar { background: #171a24; border-right: 1px solid #262a3a; }
QListWidget#categoryList { background: transparent; border: none; outline: none; }
QListWidget#categoryList::item { padding: 9px 12px; margin: 2px 6px; border-radius: 8px;
                                 color: #a9aec2; font-size: 13px; }
QListWidget#categoryList::item:hover { background: #222636; color: #ffffff; }
QListWidget#categoryList::item:selected { background: #3a3f8f; color: #ffffff; font-weight: bold; }

/* 中部技能列表 */
QWidget#skillListPanel { background: #12141a; }
QLabel#categoryTitle { color: #ffffff; font-size: 16px; font-weight: bold; padding: 4px 0px; }
QLabel#categoryDesc { color: #8b90a5; font-size: 11px; }
QListWidget#skillList { background: transparent; border: none; outline: none; }
QListWidget#skillList::item { background: #1c1f2b; border: 1px solid #2a2e3d; border-radius: 10px;
                              padding: 10px; margin: 4px 6px; color: #e6e8f0; }
QListWidget#skillList::item:hover { background: #23273a; border: 1px solid #4a5090; }
QListWidget#skillList::item:selected { background: #2b2f5c; border: 1px solid #6c7cff; }

/* 右侧表单 */
QWidget#formPanel { background: #171a24; border-left: 1px solid #262a3a; }
QScrollArea#formScroll { background: transparent; border: none; }
QWidget#formContainer { background: transparent; }
QLabel#formTitle { color: #ffffff; font-size: 18px; font-weight: bold; }
QLabel#formDesc { color: #9aa0b8; font-size: 12px; }
QLabel#fieldLabel { color: #c9cddd; font-size: 12px; font-weight: bold; }
QLabel#fieldHelp { color: #6f758d; font-size: 10px; }
QLabel#sectionLabel { color: #7c83ff; font-size: 12px; font-weight: bold; padding-top: 8px; }

QLineEdit, QTextEdit, QPlainTextEdit { background: #222636; border: 1px solid #333850;
    border-radius: 6px; color: #e6e8f0; padding: 6px 8px; font-size: 12px;
    selection-background-color: #5b6cff; }
QLineEdit:focus, QTextEdit:focus { border: 1px solid #6c7cff; }
QSpinBox, QDoubleSpinBox, QComboBox { background: #222636; border: 1px solid #333850;
    border-radius: 6px; color: #e6e8f0; padding: 4px 6px; font-size: 12px;
    selection-background-color: #5b6cff; }
QComboBox::drop-down { border: none; }
QComboBox QAbstractItemView { background: #222636; color: #e6e8f0; border: 1px solid #333850;
    selection-background-color: #3a3f8f; }

QCheckBox { color: #c9cddd; font-size: 12px; spacing: 8px; }
QCheckBox::indicator { width: 16px; height: 16px; border-radius: 4px;
    border: 1px solid #4a5070; background: #222636; }
QCheckBox::indicator:checked { background: #6c7cff; border: 1px solid #6c7cff; }

QPushButton { background: #2b3050; color: #e6e8f0; border: 1px solid #3a4060;
    border-radius: 7px; padding: 7px 14px; font-size: 12px; }
QPushButton:hover { background: #353b63; border: 1px solid #5b6cff; }
QPushButton:pressed { background: #222640; }
QPushButton#runBtn { background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 #5b6cff, stop:1 #7c5cff);
    color: #fff; font-weight: bold; font-size: 13px; padding: 10px 18px; border: none; border-radius: 8px; }
QPushButton#runBtn:hover { background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 #6c7cff, stop:1 #8c6cff); }
QPushButton#runBtn:disabled { background: #3a3f55; color: #7a8095; }
QPushButton#browseBtn { background: #262a3c; padding: 6px 10px; font-size: 11px; }

/* 日志面板 */
QWidget#logPanel { background: #0e1016; border-top: 1px solid #262a3a; }
QLabel#logTitle { color: #7c83ff; font-size: 11px; font-weight: bold; }
QTextEdit#logOutput { background: #0b0d12; border: 1px solid #222636; border-radius: 6px;
    color: #b6c0d8; font-family: Consolas, "Courier New", monospace; font-size: 11px; }
QStatusBar { background: #1c1f2b; color: #8b90a5; font-size: 11px; }
QStatusBar QLabel { color: #8b90a5; }

/* 徽章 */
QLabel#cloudBadge { background: #4a3a1a; color: #ffcc66; border-radius: 4px;
    padding: 2px 6px; font-size: 10px; }
QLabel#noteBadge { background: #2a2e3d; color: #9aa0b8; border-radius: 4px;
    padding: 2px 6px; font-size: 10px; }
QSplitter::handle { background: #262a3a; }

/* 单元测试对话框 */
QDialog#testDialog { background: #12141a; }
QLabel#testHead { color: #9aa0b8; font-size: 12px; }
QLabel#testSummary { color: #e6e8f0; font-size: 12px; font-weight: bold; }
QProgressBar#testProgress { background: #222636; border: 1px solid #333850; border-radius: 6px;
    height: 18px; text-align: center; color: #e6e8f0; font-size: 11px; }
QProgressBar#testProgress::chunk { background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 #5b6cff, stop:1 #7c5cff);
    border-radius: 5px; }
QTableWidget#testTable { background: #171a24; border: 1px solid #2a2e3d; border-radius: 6px;
    gridline-color: #262a3a; color: #e6e8f0; font-size: 12px; outline: none; }
QTableWidget#testTable::item { padding: 4px 8px; border: none; }
QTableWidget#testTable::item:alternate { background: #1b1f2b; }
QTableWidget#testTable::item:selected { background: #2b2f5c; }
QHeaderView::section { background: #1c1f2b; color: #9aa0b8; border: none;
    border-bottom: 1px solid #2a2e3d; padding: 7px 8px; font-size: 12px; font-weight: bold; }
QTextEdit#testDetail { background: #0b0d12; font-family: Consolas, "Courier New", monospace; font-size: 11px; }
QPushButton#testStartBtn { background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 #5b6cff, stop:1 #7c5cff);
    color: #fff; font-weight: bold; padding: 8px 16px; border: none; }
QPushButton#testBtn { background: #262a3c; border: 1px solid #4a5070; color: #c9cddd;
    font-size: 12px; padding: 7px 12px; border-radius: 7px; }
QPushButton#testBtn:hover { background: #3a3f8f; border: 1px solid #6c7cff; color: #fff; }
"""
