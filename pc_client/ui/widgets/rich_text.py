# -*- coding: utf-8 -*-
"""pc_client/ui/widgets/rich_text.py —— 富文本滚动区（彩色行追加，HTML 转义）（UI-01）"""
from __future__ import annotations

import html
import time

from PyQt5.QtGui import QColor
from PyQt5.QtWidgets import QTextBrowser


class RichText(QTextBrowser):
    """游戏聊天/日志风格：append_line(text, color, bold, time_prefix)。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setOpenExternalLinks(False)
        self.setLineWrapMode(QTextBrowser.WidgetWidth)

    def append_line(self, text, color=None, bold=False, time_prefix=False):
        safe = html.escape(str(text)).replace('\n', '<br/>')
        if time_prefix:
            safe = '<span style="color:#9aa0ab">[%s]</span> %s' % (
                time.strftime('%H:%M:%S'), safe)
        style = ''
        if color:
            c = QColor(color) if not isinstance(color, str) else QColor(color)
            if c.isValid():
                style += 'color:%s;' % c.name()
        if bold:
            style += 'font-weight:bold;'
        self.append('<span style="%s">%s</span>' % (style, safe) if style else safe)
        self.ensureCursorVisible()

    def append_lines(self, lines, color=None):
        for ln in lines:
            self.append_line(ln, color=color)

    def line_count(self):
        return self.document().lineCount()

    def plain(self):
        return self.toPlainText()
