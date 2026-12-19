# -*- coding: utf-8 -*-
"""pc_client/ui/theme.py —— 暗色武侠主题（QSS + 调色板 + 字体）（UI-01）"""
from PyQt5.QtGui import QFont
from PyQt5.QtWidgets import QApplication

PALETTE = {
    'bg':      '#1d1f24',   # 窗体底
    'panel':   '#26292f',   # 面板
    'panel2':  '#2e323a',   # 次级面板 / 输入
    'border':  '#3a3f49',
    'text':    '#e8e4d8',
    'muted':   '#9aa0ab',
    'gold':    '#c9a86a',   # 主强调（金）
    'accent':  '#d4af6a',
    'danger':  '#c0564f',
    'ok':      '#6fae67',
    'bar_bg':  '#1a1c20',
    'bar':     '#8f7442',
}

# 品质 → 边框色（背包格子等）
RARITY_COLORS = ['#5a5f68', '#6fae67', '#4f86c0', '#a06fc0', '#c9a86a']

QSS = """
QWidget {
    background-color: %(bg)s;
    color: %(text)s;
    font-family: "Microsoft YaHei", "SimHei", sans-serif;
    font-size: 13px;
}
QMainWindow, QDialog { background-color: %(bg)s; }
QStackedWidget > QWidget { background-color: %(bg)s; }

/* ---- 面板 ---- */
QFrame#Panel, QFrame#BagCell {
    background-color: %(panel)s;
    border: 1px solid %(border)s;
    border-radius: 4px;
}

/* ---- 列表 / 滚动 ---- */
QListView, QTextBrowser, QListWidget, QTreeWidget {
    background-color: %(panel)s;
    border: 1px solid %(border)s;
    border-radius: 4px;
    selection-background-color: %(gold)s;
    selection-color: #10121a;
    alternate-background-color: #2a2d34;
}
QScrollBar:vertical {
    background: %(bar_bg)s; width: 10px; border: none; border-radius: 5px;
}
QScrollBar::handle:vertical {
    background: %(bar)s; min-height: 24px; border-radius: 5px;
}
QScrollBar::add-line, QScrollBar::sub-line { height: 0; width: 0; }
QScrollBar:horizontal {
    background: %(bar_bg)s; height: 10px; border: none; border-radius: 5px;
}
QScrollBar::handle:horizontal {
    background: %(bar)s; min-width: 24px; border-radius: 5px;
}

/* ---- 输入 / 按钮 ---- */
QLineEdit, QSpinBox, QComboBox {
    background-color: %(panel2)s;
    border: 1px solid %(border)s;
    border-radius: 3px;
    padding: 3px 6px;
    selection-background-color: %(gold)s;
}
QPushButton {
    background-color: %(panel2)s;
    border: 1px solid %(border)s;
    border-radius: 3px;
    padding: 5px 14px;
    color: %(text)s;
}
QPushButton:hover { border-color: %(gold)s; color: %(accent)s; }
QPushButton:pressed { background-color: %(bar)s; }
QPushButton:disabled { color: %(muted)s; }

/* ---- 进度条 ---- */
QProgressBar {
    background-color: %(bar_bg)s;
    border: 1px solid %(border)s;
    border-radius: 3px;
    text-align: center;
    color: %(text)s;
}
QProgressBar::chunk { background-color: %(bar)s; border-radius: 2px; }

/* ---- Tab ---- */
QTabWidget::pane {
    border: 1px solid %(border)s; border-radius: 4px; top: -1px;
}
QTabBar::tab {
    background: %(panel2)s; color: %(muted)s;
    padding: 6px 16px; margin-right: 2px;
    border: 1px solid %(border)s; border-bottom: none;
    border-top-left-radius: 4px; border-top-right-radius: 4px;
}
QTabBar::tab:selected { background: %(panel)s; color: %(accent)s; }
QTabBar::tab:hover { color: %(text)s; }

/* ---- 状态栏 / 工具 ---- */
QStatusBar { background-color: %(panel)s; color: %(muted)s; }
QToolTip {
    background-color: %(panel2)s; color: %(text)s;
    border: 1px solid %(gold)s; padding: 4px;
}
QMessageBox { background-color: %(panel)s; }
QSplitter::handle { background-color: %(border)s; }
""" % PALETTE


def app_font():
    font = QFont('Microsoft YaHei', 9)
    font.setStyleHint(QFont.SansSerif)
    return font


def apply_theme(app):
    """给 QApplication 套主题。"""
    if not isinstance(app, QApplication):
        return
    app.setFont(app_font())
    app.setStyleSheet(QSS)
