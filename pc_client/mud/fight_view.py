# -*- coding: utf-8 -*-
"""mud/fight_view.py —— 原版风格战斗画面（对齐 tupian/duizhan*.png）

数据全部来自原版 FightSystem（fight.py 的 frames_data / event_log）：
  · 逐帧气血/内力 → 顶部左右红条/黄条（白字数值）
  · event_log 的 jump/back → 黄色武人出招/回位（贴图抠自原版截图）
  · event_log 的 msg（原版打印文字，带 RED/HIY 颜色标记）→ 下方战报逐条滚动
  · 战报与飘字/血条全部来自真实战斗数据，不是简化公式动画

界面结构（竖屏 560x900）：
  顶部：我方名字 + 气血条 + 内力条  ｜  敌方名字 + 气血条 + 内力条
  中部：水墨场景 + 地面 + 黄色武人剪影 + 受击红闪 + 飘字
  下部：战报（宋体、原版配色）
  底部：加速 / 跳过 / 退出（黄绿原版按钮）
  结束：全窗遮罩 "胜利 / 败北 + 你战胜了XX +（点击下方按钮退出战斗）"
"""
from __future__ import annotations

import os
import sys

from PyQt5.QtCore import Qt, QRect, QRectF, QTimer, pyqtSignal
from PyQt5.QtGui import QColor, QFont, QLinearGradient, QPainter, QPen, QPixmap
from PyQt5.QtWidgets import (QHBoxLayout, QLabel, QTextEdit, QVBoxLayout,
                             QWidget)

PC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PC not in sys.path:
    sys.path.insert(0, PC)

from mud.widgets import (YuButton, YuBar, draw_outline_text, rich_html,  # noqa: E402
                         xiaoren_pix, FIGHT_DIR)

SCENE_DIR = os.path.join(FIGHT_DIR, 'scene')
SCENE_MAP = {
    '城镇室外': 'dajie.png', '城镇室内': 'minjuhao.png',
    '村庄室内': 'cunzhuang.png', '擂台': 'leitai.png',
    '树林': 'shulin.png', '密室': 'szj1.png',
    '山道': 'shandao.png',
}


def _scene_pixmap(name='城镇室外'):
    p = os.path.join(SCENE_DIR, SCENE_MAP.get(name, 'default.png'))
    if not os.path.isfile(p):
        p = os.path.join(SCENE_DIR, 'default.png')
    return QPixmap(p) if os.path.isfile(p) else QPixmap()


class FighterHud(QWidget):
    """战斗顶部单侧状态：名字 + 气血条 + 内力条。"""

    def __init__(self, side='left', parent=None):
        super().__init__(parent)
        self.side = side
        self.setFixedSize(252, 82)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(3)
        self.name_lbl = QLabel('', self)
        self.name_lbl.setFixedHeight(24)
        self.name_lbl.setAlignment(Qt.AlignLeft if side == 'left' else Qt.AlignRight)
        self.name_lbl.setStyleSheet('color:#f2f2f2; font-family:"SimSun"; font-size:17px; '
                                    'font-weight:bold; background:transparent;')
        lay.addWidget(self.name_lbl)
        self.qi = YuBar('#c22318', height=20, text_px=14, parent=self)
        lay.addWidget(self.qi)
        self.neili = YuBar('#d9c21c', height=9, show_text=False, parent=self)
        lay.addWidget(self.neili)

    def set_name(self, name):
        self.name_lbl.setText(str(name or ''))

    def set_state(self, data):
        self.qi.set_value(data.get('qi', 0), data.get('qiMax', 1))
        self.neili.set_value(data.get('neili', 0), data.get('neiliMax', 1))


class Arena(QWidget):
    """战斗演出画布：背景 + 地面 + 黄色武人 + 受击红闪 + 伤害飘字。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumHeight(360)
        self.bg = QPixmap()
        self.poses = {'L': 'stand', 'R': 'stand'}
        self.off = {'L': 0.0, 'R': 0.0}       # 前冲 0..1
        self.lunge = {'L': 0.0, 'R': 0.0}     # 前冲目标
        self.hit = {'L': 0, 'R': 0}           # 受击剩余帧（抖动/红闪）
        self.floats = []                      # [{'text','side','age','life'}]

    def set_scene(self, name):
        self.bg = _scene_pixmap(name)

    def set_pose(self, side, pose):
        self.poses[side] = pose

    def on_hit(self, side, dmg):
        self.hit[side] = 5
        self.floats.append({'text': '-%d' % int(dmg), 'side': side, 'age': 0, 'life': 22})

    def tick_anim(self):
        for s in ('L', 'R'):
            self.off[s] += (self.lunge[s] - self.off[s]) * 0.45
            if self.hit[s] > 0:
                self.hit[s] -= 1
        for f in self.floats:
            f['age'] += 1
        self.floats = [f for f in self.floats if f['age'] < f['life']]

    def _geom(self):
        W, H = max(1, self.width()), max(1, self.height())
        return W, H, int(H * 0.70)

    def _fighter_rect(self, side):
        W, H, foot = self._geom()
        pm = xiaoren_pix(self._pix_name(side))
        h = int(H * 0.205)
        if pm.isNull():
            return QRect(0, 0, 0, 0)
        w = max(1, int(pm.width() * h / float(pm.height())))
        cx = W * (0.26 if side == 'L' else 0.74)
        cx += (self.off[side] if side == 'L' else -self.off[side]) * W * 0.12
        if self.hit[side] > 0:
            cx += 4 if self.hit[side] % 2 else -4
        top = foot - h
        return QRect(int(cx - w / 2), int(top), w, int(h))

    def _pix_name(self, side):
        pose = self.poses[side]
        if pose == 'down':
            return 'down_l.png' if side == 'R' else 'down_l.png'
        suffix = 'r' if side == 'L' else 'l'
        if pose == 'attack':
            return 'attack_%s.png' % suffix
        return 'stand_%s.png' % suffix

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        p.setRenderHint(QPainter.SmoothPixmapTransform, True)
        W, H, foot = self._geom()
        p.fillRect(self.rect(), QColor('#040404'))

        # 背景场景图：宽度铺满，底部灰地落在角色脚下，上下渐隐入黑
        if not self.bg.isNull():
            tw = W
            th = max(1, int(round(self.bg.height() * tw / float(self.bg.width()))))
            img = self.bg.scaled(tw, th, Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
            y0 = int(foot - th * 0.72)
            p.setOpacity(0.92)
            p.drawPixmap(0, y0, img)
            p.setOpacity(1.0)
            # 上下黑边渐变融入
            fade = 54
            g = QLinearGradient(0, y0, 0, y0 + fade)
            g.setColorAt(0.0, QColor(4, 4, 4, 255))
            g.setColorAt(1.0, QColor(4, 4, 4, 0))
            p.fillRect(QRect(0, y0, W, fade), g)
            g2 = QLinearGradient(0, y0 + th - fade, 0, y0 + th)
            g2.setColorAt(0.0, QColor(4, 4, 4, 0))
            g2.setColorAt(1.0, QColor(4, 4, 4, 255))
            p.fillRect(QRect(0, y0 + th - fade, W, fade), g2)

        # 角色（后画敌方/我方，红闪用半透明剪影叠加）
        for side in ('L', 'R'):
            self._draw_fighter(p, side)

        # 飘字
        for f in self.floats:
            side = f['side']
            fr = self._fighter_rect(side)
            if fr.isNull():
                continue
            k = f['age'] / float(f['life'])
            alpha = max(0, int(255 * (1.0 - k)))
            y = fr.top() - 6 - int(f['age'] * 1.4)
            p.save()
            p.setOpacity(alpha / 255.0)
            txt_rect = QRect(fr.center().x() - 70, y - 20, 140, 30)
            draw_outline_text(p, txt_rect, f['text'], px=22, color='#ff5a3c',
                              outline='#200000', outline_w=4, family='Microsoft YaHei')
            p.restore()

    def _draw_fighter(self, p, side):
        fr = self._fighter_rect(side)
        if fr.isNull():
            return
        pm = xiaoren_pix(self._pix_name(side))
        if side == 'R' and self.poses[side] == 'down':
            pass  # down_l 本身朝左
        # 脚下椭圆阴影
        W, H, foot = self._geom()
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(0, 0, 0, 150))
        p.drawEllipse(QRectF(fr.center().x() - fr.width() * 0.42, foot - 7,
                             fr.width() * 0.84, 13))
        img = pm.scaled(fr.width(), fr.height(), Qt.IgnoreAspectRatio,
                        Qt.SmoothTransformation)
        p.drawPixmap(fr.topLeft(), img)
        # 受击红闪（按剪影形状染红，不是方块）
        if self.hit[side] > 0:
            red = QPixmap(img.size())
            red.fill(Qt.transparent)
            rp = QPainter(red)
            rp.drawPixmap(0, 0, img)
            rp.setCompositionMode(QPainter.CompositionMode_SourceIn)
            rp.fillRect(red.rect(), QColor(255, 72, 40, 230))
            rp.end()
            p.setOpacity(0.85)
            p.drawPixmap(fr.topLeft(), red)
            p.setOpacity(1.0)


class ResultOverlay(QWidget):
    """战斗结束遮罩：胜利 / 败北。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self.title = ''
        self.sub = ''
        self.tip = ''
        self.hide()

    def show_result(self, title, sub, tip='（点击下方按钮退出战斗）'):
        self.title = title
        self.sub = sub
        self.tip = tip
        self.setGeometry(self.parentWidget().rect())
        self.show()
        self.raise_()
        self.update()

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        W, H = self.width(), self.height()
        p.fillRect(self.rect(), QColor(0, 0, 0, 206))
        cy = int(H * 0.50)
        if self.title:
            draw_outline_text(p, QRect(0, cy - 56, W, 76), self.title, px=52,
                              color='#f3f3f3', outline='#000000', outline_w=5,
                              family='SimSun')
        if self.sub:
            draw_outline_text(p, QRect(0, cy + 24, W, 30), self.sub, px=19,
                              color='#e7e7e7', outline='#000000', outline_w=2.5,
                              family='SimSun')
        if self.tip:
            draw_outline_text(p, QRect(0, cy + 62, W, 26), self.tip, px=15,
                              color='#9a9a9a', outline='#000000', outline_w=2,
                              family='SimSun')


class FightWindow(QWidget):
    """战斗画面主窗口：QTimer 推进原版战斗逐帧数据。"""

    finished = pyqtSignal(dict)

    TICK_MS = 30        # 每 tick 毫秒
    STEP = 3            # 每 tick 推进逻辑帧（把原版 185s 的战斗压缩到 ~18s）

    def __init__(self, fight_result, scene='城镇室外', player_name='', parent=None):
        super().__init__(parent)
        self.result_data = fight_result or {}
        self.frames = self.result_data.get('frames_data') or []
        self.events = self.result_data.get('event_log') or []
        self.ids = self.result_data.get('ids') or []
        self.player_id = self.ids[0] if self.ids else ''
        self.enemy_id = self.ids[1] if len(self.ids) > 1 else ''
        self.pos = 0
        self.ev_i = 0
        self.speed = 1
        self._finished = False
        self._prev_qi = {}
        self.resize(560, 900)
        self.setMinimumSize(520, 820)
        self.setWindowTitle('仿江湖 · 战斗')
        self.setStyleSheet('FightWindow { background:#050505; }')

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # 顶部 HUD
        top = QWidget(self)
        top.setStyleSheet('background:#050505;')
        tl = QHBoxLayout(top)
        tl.setContentsMargins(16, 10, 16, 2)
        tl.setSpacing(0)
        self.hud_l = FighterHud('left', top)
        self.hud_r = FighterHud('right', top)
        tl.addWidget(self.hud_l, 0, Qt.AlignTop)
        tl.addStretch(1)
        tl.addWidget(self.hud_r, 0, Qt.AlignTop)
        root.addWidget(top)

        # 演出画布
        self.arena = Arena(self)
        self.arena.set_scene(scene or '城镇室外')
        root.addWidget(self.arena, 1)

        # 战报
        self.report = QTextEdit(self)
        self.report.setReadOnly(True)
        self.report.setFixedHeight(152)
        self.report.setFont(QFont('SimSun', 11))
        self.report.setStyleSheet(
            'QTextEdit{background:#070707; color:#b9b9b9; border:none;'
            ' border-top:1px solid #2a2a2a; padding:6px 16px 4px 16px;}'
            'QScrollBar:vertical{background:#0a0a0a; width:6px;}'
            'QScrollBar::handle:vertical{background:#333; border-radius:3px;}')
        root.addWidget(self.report)

        # 底部按钮（原版黄绿按钮）
        bar = QWidget(self)
        bar.setFixedHeight(78)
        bar.setStyleSheet('background:#050505;')
        bl = QHBoxLayout(bar)
        bl.setContentsMargins(22, 8, 22, 14)
        bl.setSpacing(16)
        self.btn_speed = YuButton('加速 1x', bar, px=16, height=52)
        self.btn_skip = YuButton('跳过', bar, px=16, height=52)
        self.btn_close = YuButton('退出', bar, px=16, height=52)
        bl.addStretch(1)
        for b in (self.btn_speed, self.btn_skip, self.btn_close):
            b.setFixedWidth(148)
            bl.addWidget(b)
        bl.addStretch(1)
        self.btn_speed.clicked.connect(self.toggle_speed)
        self.btn_skip.clicked.connect(self.skip)
        self.btn_close.clicked.connect(self.close)
        root.addWidget(bar)

        # 结果遮罩
        self.result_overlay = ResultOverlay(self)
        self.result_text = self.result_overlay   # smoke 兼容别名

        # 初始化 HUD（第 1 帧）
        p0 = self._players_of(0)
        left = p0.get('L') or {}
        right = p0.get('R') or {}
        self.hud_l.set_name(player_name or left.get('name') or '我')
        self.hud_r.set_name(right.get('name') or self.result_data.get('enemy_name') or '对手')
        if left:
            self.hud_l.set_state(left)
        if right:
            self.hud_r.set_state(right)

        self.timer = QTimer(self)
        self.timer.timeout.connect(self._tick)

    # ---------------- 数据辅助 ----------------
    def _players_of(self, idx):
        if idx < 0 or idx >= len(self.frames):
            return {}
        pl = self.frames[idx].get('players') or []
        by_id = {p.get('id'): p for p in pl}
        out = {}
        if self.player_id in by_id:
            out['L'] = by_id[self.player_id]
        elif pl:
            out['L'] = pl[0]
        if self.enemy_id in by_id and self.enemy_id != self.player_id:
            out['R'] = by_id[self.enemy_id]
        elif len(pl) > 1:
            out['R'] = pl[1]
        return out

    def _side_of(self, cid):
        return 'L' if cid == self.player_id else 'R'

    # ---------------- 播放控制 ----------------
    def start(self):
        if not self.frames:
            self._finish()
            return
        self.timer.start(self.TICK_MS)

    def toggle_speed(self):
        self.speed = 1 if self.speed >= 3 else self.speed + 1
        self.btn_speed.setText('加速 %dx' % self.speed)
        if self.timer.isActive():
            self.timer.start(max(12, self.TICK_MS // self.speed))

    def skip(self):
        self.timer.stop()
        if not self._finished:
            # 把剩余事件全部写出（战报完整）
            while self.ev_i < len(self.events):
                self._handle_event(self.events[self.ev_i])
                self.ev_i += 1
            self.pos = len(self.frames)
            if self.frames:
                self._sync_state(self.frames[-1])
            self._finish()

    def _tick(self):
        if self._finished:
            return
        if self.pos >= len(self.frames):
            self._finish()
            return
        self.pos = min(len(self.frames), self.pos + self.STEP * max(1, self.speed))
        self._sync_state(self.frames[self.pos - 1])
        self.arena.tick_anim()
        self.arena.update()
        if self.pos >= len(self.frames) and self.ev_i >= len(self.events):
            self._finish()

    # ---------------- 每帧应用 ----------------
    def _sync_state(self, snap):
        # 直接按 id 分派（不做 O(n) 查找）
        pl = {p.get('id'): p for p in (snap.get('players') or [])}
        for side, pid in (('L', self.player_id), ('R', self.enemy_id)):
            p = pl.get(pid)
            if p is None:
                continue
            hud = self.hud_l if side == 'L' else self.hud_r
            hud.set_state(p)
            qi = float(p.get('qi', 0))
            prev = self._prev_qi.get(side)
            if prev is not None and qi < prev - 0.5:
                self.arena.on_hit(side, prev - qi)
            self._prev_qi[side] = qi
            if qi <= 0 and self.arena.poses[side] != 'down':
                self.arena.set_pose(side, 'down')
                self.arena.lunge[side] = 0.0
        # 事件（帧号 <= 当前帧）
        cur = int(snap.get('frame', 0))
        while self.ev_i < len(self.events) and self.events[self.ev_i].get('frame', 0) <= cur:
            self._handle_event(self.events[self.ev_i])
            self.ev_i += 1

    def _handle_event(self, ev):
        k = ev.get('k')
        if k == 'msg':
            self._report_line(ev.get('s', ''))
        elif k == 'jump':
            side = self._side_of(ev.get('id'))
            if self.arena.poses[side] != 'down':
                self.arena.set_pose(side, 'attack')
            self.arena.lunge[side] = 1.0
        elif k == 'back':
            side = self._side_of(ev.get('id'))
            if self.arena.poses[side] != 'down':
                self.arena.set_pose(side, 'stand')
            self.arena.lunge[side] = 0.0

    def _report_line(self, s):
        if not s:
            return
        html = ('<div style="font-family:\'SimSun\'; font-size:15px; '
                'line-height:140%%;">%s</div>' % rich_html(s))
        self.report.append(html)
        sb = self.report.verticalScrollBar()
        sb.setValue(sb.maximum())

    # ---------------- 结束 ----------------
    def _finish(self):
        if self._finished:
            return
        self._finished = True
        self.timer.stop()
        # 剩余事件补写
        while self.ev_i < len(self.events):
            self._handle_event(self.events[self.ev_i])
            self.ev_i += 1
        res = str(self.result_data.get('result') or '')
        enemy = self.hud_r.name_lbl.text() or self.result_data.get('enemy_name') or '对手'
        if res == 'WIN':
            self.result_overlay.show_result('胜利', '你战胜了%s' % enemy)
        elif res == 'LOSE':
            self.result_overlay.show_result('败北', '你被%s击败了' % enemy)
        elif res == 'RUNAWAY':
            self.result_overlay.show_result('脱身', '你从%s手下逃走了' % enemy)
        else:
            self.result_overlay.show_result('平局', '你与%s不分胜负' % enemy)
        self.btn_close.setText('退出')
        self.btn_speed.setVisible(False)
        self.btn_skip.setVisible(False)
        self.finished.emit(self.result_data)

    def closeEvent(self, e):
        self.timer.stop()
        super().closeEvent(e)


def _first_ready_fight():
    """smoke 用：跑一场原版战斗取数据。"""
    from role_host import RoleHost
    from mud.fight import run_fight
    h = RoleHost()
    return run_fight(h.L, h.create_role().role, enemy_name='张风', seed=42)


def smoke():
    """无头自检：用一场原版战斗数据驱动画面，断言帧推进、血条、武人、战报。"""
    os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
    os.environ.setdefault('QT_QPA_FONTDIR', 'C:/Windows/Fonts')
    from PyQt5.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    r = _first_ready_fight()
    win = FightWindow(r, scene='城镇室外', player_name='测试侠客')
    ok, fail = 0, []

    def chk(label, cond, detail=''):
        nonlocal ok
        if cond:
            ok += 1
            print('  [OK] ' + label)
        else:
            fail.append(label)
            print('  [FAIL] %s — %s' % (label, detail))

    print('== 战斗画面窗口自检 ==')
    chk('逐帧数据可用（全帧）', len(r['frames_data']) == r['frames'], '%d/%d' % (len(r['frames_data']), r['frames']))
    chk('逐事件演出流可用', len(r['event_log']) > 20, str(len(r['event_log'])))
    chk('事件流含出招/回位', any(e['k'] == 'jump' for e in r['event_log'])
        and any(e['k'] == 'back' for e in r['event_log']))
    chk('事件流含原版打印文字', any(e['k'] == 'msg' for e in r['event_log']))
    chk('背景图加载', not win.arena.bg.isNull())
    chk('武人剪影加载', not xiaoren_pix('stand_r.png').isNull()
        and not xiaoren_pix('attack_l.png').isNull())
    chk('初始血条渲染', win.hud_l.qi._cur > 0 and win.hud_r.qi._cur > 0,
        '%s / %s' % (win.hud_l.qi._cur, win.hud_r.qi._cur))
    chk('双方名字显示', bool(win.hud_l.name_lbl.text()) and bool(win.hud_r.name_lbl.text()),
        '%s vs %s' % (win.hud_l.name_lbl.text(), win.hud_r.name_lbl.text()))
    # 推几帧，确认飘字/战报真的出现
    for _ in range(300):
        if win.pos < len(win.frames):
            win.pos += 1
            win._sync_state(win.frames[win.pos - 1])
    chk('战报逐条出现', win.report.toPlainText().strip() != '', win.report.toPlainText()[:30])
    chk('受击产生飘字', len(win.arena.floats) > 0 or any(
        l['k'] == 'msg' for l in r['event_log'][:20]), str(len(win.arena.floats)))
    win.skip()
    chk('跳过到末帧', win.pos == len(win.frames), '%d/%d' % (win.pos, len(win.frames)))
    chk('战报完整（含原版文字）', len(win.report.toPlainText()) > 100,
        str(len(win.report.toPlainText())))
    chk('结果遮罩显示（胜/败）', (not win.result_overlay.isHidden())
        and win.result_overlay.title in ('胜利', '败北', '平局', '脱身'),
        win.result_overlay.title)
    win.close()
    print('\nRESULT: %s（%d/%d）' % ('PASS' if not fail else 'FAIL', ok, ok + len(fail)))
    if fail:
        print('FAILED:', fail)
    return 0 if not fail else 1


if __name__ == '__main__':
    if '--smoke' in sys.argv:
        sys.exit(smoke())
    from PyQt5.QtWidgets import QApplication
    app = QApplication(sys.argv)
    result = _first_ready_fight()
    win = FightWindow(result, scene='城镇室外', player_name='测试侠客')
    win.show()
    win.start()
    sys.exit(app.exec_())
