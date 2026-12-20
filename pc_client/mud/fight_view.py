# -*- coding: utf-8 -*-
"""mud/fight_view.py —— 原版风格战斗画面（PC 自适应版 + 移动打击动画）

数据来自原版 FightSystem（fight.py 的 frames_data / event_log）：
  · 逐帧气血/内力 → 顶部左右红条/黄条
  · event_log 的 jump/back → 我方/敌方在场地内冲刺接敌、攻击、退回原位
  · 逐帧气血下降 → 受击后仰 + 人形红闪 + 伤害飘字
  · event_log 的 msg（原版打印文字带 RED/HIY 颜色标记）→ 下方战报逐条滚动

武人动作帧素材来自原版战斗录屏（tupian/Screenrecording_*.mp4，见 tools/make_youxia.py）：
  idle_r / idle_l      待机（我方朝右 / 敌方朝左）
  run_r1/2 / run_l1/2  移动（2 帧循环）
  attack_r / attack_l  突刺
  hit_l / hit_r        受击后仰
  down                 倒地

布局为 PC 窗口自适应（默认 1120x760，可自由缩放）：
  顶部 HUD：左右各一（名字 + 气血条 + 内力条）
  中部舞台：水墨场景 + 地面 + 武人动画
  下部战报：宋体多色
  底部按钮：加速 / 跳过 / 退出（黄绿原版按钮）
  结束遮罩：胜利 / 败北 / 平局 / 脱身
"""
from __future__ import annotations

import os
import sys

from PyQt5.QtCore import Qt, QRect, QRectF, QTimer, pyqtSignal
from PyQt5.QtGui import QColor, QLinearGradient, QPainter, QPixmap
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

# 贴图脚底锚点（相对贴图宽度比例，tools/make_youxia.py 产出时按底部 20% 像素统计）
SPRITE_ANCHOR = {
    'idle_r.png': 0.49, 'idle_l.png': 0.42,
    'run_r1.png': 0.37, 'run_r2.png': 0.38, 'run_l1.png': 0.62, 'run_l2.png': 0.61,
    'attack_r.png': 0.68, 'attack_l.png': 0.31,
    'hit_l.png': 0.47, 'hit_r.png': 0.52, 'down.png': 0.50,
}
REF_H = 156.0            # 统一缩放基准（2x 贴图参考高度）


def _scene_pixmap(name='城镇室外'):
    p = os.path.join(SCENE_DIR, SCENE_MAP.get(name, 'default.png'))
    if not os.path.isfile(p):
        p = os.path.join(SCENE_DIR, 'default.png')
    return QPixmap(p) if os.path.isfile(p) else QPixmap()


class FighterHud(QWidget):
    """战斗顶部单侧状态：名字 + 气血条 + 内力条（宽度自适应）。"""

    def __init__(self, side='left', parent=None):
        super().__init__(parent)
        self.side = side
        self.setMinimumWidth(200)
        self.setFixedHeight(78)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(4)
        self.name_lbl = QLabel('', self)
        self.name_lbl.setFixedHeight(24)
        self.name_lbl.setAlignment(Qt.AlignLeft if side == 'left' else Qt.AlignRight)
        self.name_lbl.setStyleSheet('color:#f2f2f2; font-family:"SimSun"; font-size:18px; '
                                    'font-weight:bold; background:transparent;')
        lay.addWidget(self.name_lbl)
        self.qi = YuBar('#c22318', height=22, text_px=15, parent=self)
        lay.addWidget(self.qi)
        self.neili = YuBar('#d9c21c', height=10, show_text=False, parent=self)
        lay.addWidget(self.neili)

    def set_name(self, name):
        self.name_lbl.setText(str(name or ''))

    def set_state(self, data):
        self.qi.set_value(data.get('qi', 0), data.get('qiMax', 1))
        self.neili.set_value(data.get('neili', 0), data.get('neiliMax', 1))


class Arena(QWidget):
    """战斗演出舞台：背景 + 地面 + 武人移动/攻击/受击/倒地 + 伤害飘字。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumHeight(300)
        self.bg = QPixmap()
        self.home = {'L': 0.20, 'R': 0.80}          # 站位比例（左右拉开）
        self.x = dict(self.home)                    # 当前 x 比例
        self.target = dict(self.home)               # 移动目标 x 比例
        self.state = {'L': 'idle', 'R': 'idle'}     # idle / run / attack / hit / down
        self._ret_attack = {'L': False, 'R': False}
        self.hit_t = {'L': 0, 'R': 0}
        self.anim_t = {'L': 0, 'R': 0}
        self.floats = []                            # [{'text','side','age','life'}]
        self._scale = 1.0
        self._h_fig = 150
        self._foot = 0

    # ---------- 外部事件（由 FightWindow 按 event_log 驱动） ----------
    def set_scene(self, name):
        self.bg = _scene_pixmap(name)

    def _gap_ratio(self):
        return max(0.07, min(0.20, 130.0 * self._scale / max(1, self.width())))

    def on_jump(self, side):
        """出招：冲向对手身前。"""
        if self.state[side] == 'down':
            return
        gap = self._gap_ratio()
        if side == 'L':
            self.target['L'] = self.x['R'] - gap
        else:
            self.target['R'] = self.x['L'] + gap
        self.target[side] = max(0.08, min(0.92, self.target[side]))
        self.state[side] = 'run'
        self._ret_attack[side] = True

    def on_back(self, side):
        """收招：回原位。"""
        if self.state[side] == 'down':
            return
        self.target[side] = self.home[side]
        self.state[side] = 'run'
        self._ret_attack[side] = False

    def on_hit(self, side, dmg):
        if dmg <= 0:
            return
        self.floats.append({'text': '-%d' % int(round(dmg)), 'side': side,
                            'age': 0, 'life': 22})
        if self.state[side] != 'down':
            self.state[side] = 'hit'
            self.hit_t[side] = 5

    def on_down(self, side):
        self.state[side] = 'down'
        self.target[side] = self.x[side]
        self._ret_attack[side] = False

    def tick_anim(self):
        for s in ('L', 'R'):
            self.anim_t[s] += 1
            st = self.state[s]
            if st == 'run':
                dx = self.target[s] - self.x[s]
                self.x[s] += dx * 0.55
                if abs(dx) < 0.012:
                    self.x[s] = self.target[s]
                    self.state[s] = 'attack' if self._ret_attack[s] else 'idle'
            elif st == 'hit':
                self.hit_t[s] -= 1
                if self.hit_t[s] <= 0:
                    self.state[s] = 'idle'
        for f in self.floats:
            f['age'] += 1
        self.floats = [f for f in self.floats if f['age'] < f['life']]

    # ---------- 几何 ----------
    def _geom(self):
        W, H = max(1, self.width()), max(1, self.height())
        h_fig = max(96.0, min(240.0, H * 0.34))
        scale = h_fig / REF_H
        foot = int(H * 0.64)
        return W, H, h_fig, scale, foot

    def _pix_name(self, side):
        st = self.state[side]
        suffix = 'r' if side == 'L' else 'l'
        if st == 'down':
            return 'down.png'
        if st == 'hit':
            return 'hit_%s.png' % suffix
        if st == 'attack':
            return 'attack_%s.png' % suffix
        if st == 'run':
            f = 1 + (self.anim_t[side] // 3) % 2
            return 'run_%s%d.png' % (suffix, f)
        return 'idle_%s.png' % suffix

    def _sprite_rect(self, side, name, scale, foot):
        pm = xiaoren_pix(name)
        if pm.isNull():
            return QRect(), pm
        w = int(pm.width() * scale)
        h = int(pm.height() * scale)
        x_px = self.x[side] * self.width()
        if self.state[side] == 'hit':
            x_px += 4 if self.hit_t[side] % 2 else -4
        anchor = SPRITE_ANCHOR.get(name, 0.5)
        left = int(x_px - w * anchor)
        top = int(foot - h)
        return QRect(left, top, w, h), pm

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        p.setRenderHint(QPainter.SmoothPixmapTransform, True)
        W, H, h_fig, scale, foot = self._geom()
        self._scale, self._h_fig, self._foot = scale, h_fig, foot
        p.fillRect(self.rect(), QColor('#040404'))

        # 背景场景图：宽度铺满、底边过脚底，上下渐隐融黑
        if not self.bg.isNull():
            tw = W
            th = max(1, int(round(self.bg.height() * tw / float(self.bg.width()))))
            img = self.bg.scaled(tw, th, Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
            y0 = int(foot - th * 0.70)
            p.setOpacity(0.90)
            p.drawPixmap(0, y0, img)
            p.setOpacity(1.0)
            fade = max(24, min(64, th // 5))
            g = QLinearGradient(0, y0, 0, y0 + fade)
            g.setColorAt(0.0, QColor(4, 4, 4, 255))
            g.setColorAt(1.0, QColor(4, 4, 4, 0))
            p.fillRect(QRect(0, y0, W, fade), g)
            g2 = QLinearGradient(0, y0 + th - fade, 0, y0 + th)
            g2.setColorAt(0.0, QColor(4, 4, 4, 0))
            g2.setColorAt(1.0, QColor(4, 4, 4, 255))
            p.fillRect(QRect(0, y0 + th - fade, W, fade), g2)
        else:
            p.fillRect(QRect(0, foot - 34, W, 68), QColor(48, 50, 54))

        # 角色（按 x 排序，靠近的显示在上层）
        order = sorted(('L', 'R'), key=lambda s: self.x[s])
        for side in order:
            self._draw_fighter(p, side, scale, foot)

        # 飘字
        for f in self.floats:
            side = f['side']
            k = f['age'] / float(f['life'])
            alpha = max(0.0, 1.0 - k)
            x_px = self.x[side] * W
            y = int(foot - h_fig - 8 - int(f['age'] * 1.5 * max(0.8, scale)))
            p.save()
            p.setOpacity(alpha)
            tr = QRect(int(x_px - 80 * scale), y - int(28 * scale),
                       int(160 * scale), int(34 * scale))
            draw_outline_text(p, tr, f['text'], px=max(20, int(26 * scale)),
                              color='#ff5a3c', outline='#1c0000', outline_w=4.5,
                              family='Microsoft YaHei')
            p.restore()

    def _draw_fighter(self, p, side, scale, foot):
        name = self._pix_name(side)
        fr, pm = self._sprite_rect(side, name, scale, foot)
        if pm.isNull():
            return
        # 脚下阴影（用 idle 宽度做基准）
        idle = xiaoren_pix('idle_r.png' if side == 'L' else 'idle_l.png')
        iw = (idle.width() if not idle.isNull() else 100) * scale
        cx = self.x[side] * self.width()
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(0, 0, 0, 150))
        p.drawEllipse(QRectF(cx - iw * 0.42, foot - 8 * scale, iw * 0.84, 14 * scale))
        # 贴图缩放绘制
        img = pm.scaled(fr.width(), fr.height(), Qt.IgnoreAspectRatio,
                        Qt.SmoothTransformation)
        p.drawPixmap(fr.topLeft(), img)
        # 受击人形红闪
        if self.state[side] == 'hit' and self.hit_t[side] > 0:
            red = QPixmap(img.size())
            red.fill(Qt.transparent)
            rp = QPainter(red)
            rp.drawPixmap(0, 0, img)
            rp.setCompositionMode(QPainter.CompositionMode_SourceIn)
            rp.fillRect(red.rect(), QColor(255, 72, 40, 235))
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
        pw = self.parentWidget()
        # 遮罩不盖底部按钮栏（原版结算时按钮依然可点）
        self.setGeometry(0, 0, pw.width(), max(0, pw.height() - 84))
        self.show()
        self.raise_()
        self.update()

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        W, H = self.width(), self.height()
        p.fillRect(self.rect(), QColor(0, 0, 0, 200))
        cy = int(H * 0.46)
        if self.title:
            draw_outline_text(p, QRect(0, cy - 60, W, 84), self.title, px=54,
                              color='#f3f3f3', outline='#000000', outline_w=5,
                              family='SimSun')
        if self.sub:
            draw_outline_text(p, QRect(0, cy + 26, W, 32), self.sub, px=20,
                              color='#e7e7e7', outline='#000000', outline_w=2.5,
                              family='SimSun')
        if self.tip:
            draw_outline_text(p, QRect(0, cy + 66, W, 26), self.tip, px=15,
                              color='#9a9a9a', outline='#000000', outline_w=2,
                              family='SimSun')


class FightWindow(QWidget):
    """战斗画面主窗口：QTimer 推进原版战斗数据 + 移动打击动画。"""

    finished = pyqtSignal(dict)

    TICK_MS = 33        # 每 tick 毫秒（≈30fps 的动画节奏）
    STEP = 2            # 每 tick 推进逻辑帧（1851 帧 ≈ 30s，可加速/跳过）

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
        self.resize(1120, 760)
        self.setMinimumSize(760, 560)
        self.setWindowTitle('仿江湖 · 战斗')
        self.setStyleSheet('FightWindow { background:#050505; }')

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # 顶部 HUD（左右各占一半，自适应宽度）
        top = QWidget(self)
        top.setStyleSheet('background:#050505;')
        tl = QHBoxLayout(top)
        tl.setContentsMargins(28, 12, 28, 4)
        tl.setSpacing(32)
        self.hud_l = FighterHud('left', top)
        self.hud_r = FighterHud('right', top)
        tl.addWidget(self.hud_l, 1)
        tl.addWidget(self.hud_r, 1)
        root.addWidget(top)

        # 舞台
        self.arena = Arena(self)
        self.arena.set_scene(scene or '城镇室外')
        root.addWidget(self.arena, 1)

        # 战报
        self.report = QTextEdit(self)
        self.report.setReadOnly(True)
        self.report.setFixedHeight(168)
        self.report.setStyleSheet(
            'QTextEdit{background:#070707; color:#b9b9b9; border:none;'
            ' border-top:1px solid #2a2a2a; padding:8px 28px 6px 28px;'
            ' font-family:"SimSun"; font-size:15px;}'
            'QScrollBar:vertical{background:#0a0a0a; width:6px;}'
            'QScrollBar::handle:vertical{background:#333; border-radius:3px;}')
        root.addWidget(self.report)

        # 底部按钮
        bar = QWidget(self)
        bar.setFixedHeight(78)
        bar.setStyleSheet('background:#050505;')
        bl = QHBoxLayout(bar)
        bl.setContentsMargins(28, 8, 28, 14)
        bl.setSpacing(18)
        self.btn_speed = YuButton('加速 1x', bar, px=16, height=52)
        self.btn_skip = YuButton('跳过', bar, px=16, height=52)
        self.btn_close = YuButton('退出', bar, px=16, height=52)
        bl.addStretch(1)
        for b in (self.btn_speed, self.btn_skip, self.btn_close):
            b.setFixedWidth(170)
            bl.addWidget(b)
        bl.addStretch(1)
        self.btn_speed.clicked.connect(self.toggle_speed)
        self.btn_skip.clicked.connect(self.skip)
        self.btn_close.clicked.connect(self.close)
        root.addWidget(bar)

        self.result_overlay = ResultOverlay(self)
        self.result_text = self.result_overlay   # smoke 兼容别名

        # 初始 HUD
        p0 = self._players_of(0)
        left, right = p0.get('L') or {}, p0.get('R') or {}
        self.hud_l.set_name(player_name or left.get('name') or '我')
        self.hud_r.set_name(right.get('name') or self.result_data.get('enemy_name') or '对手')
        if left:
            self.hud_l.set_state(left)
        if right:
            self.hud_r.set_state(right)

        self.timer = QTimer(self)
        self.timer.timeout.connect(self._tick)

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self.report.setFixedHeight(max(120, min(220, int(self.height() * 0.21))))
        if self.result_overlay.isVisible():
            self.result_overlay.setGeometry(0, 0, self.width(), max(0, self.height() - 84))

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

    def skip(self):
        self.timer.stop()
        if not self._finished:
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
            if qi <= 0 and self.arena.state[side] != 'down':
                self.arena.on_down(side)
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
            if self.arena.state[side] != 'down':
                self.arena.on_jump(side)
        elif k == 'back':
            side = self._side_of(ev.get('id'))
            if self.arena.state[side] != 'down':
                self.arena.on_back(side)

    def _report_line(self, s):
        if not s:
            return
        html = ('<div style="font-family:SimSun; font-size:15px; '
                'line-height:145%%;">%s</div>' % rich_html(s))
        self.report.append(html)
        sb = self.report.verticalScrollBar()
        sb.setValue(sb.maximum())

    # ---------------- 结束 ----------------
    def _finish(self):
        if self._finished:
            return
        self._finished = True
        self.timer.stop()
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
    """无头自检：用一场原版战斗数据驱动画面，断言帧推进、血条、武人动画、战报。"""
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
    names = ['idle_r.png', 'idle_l.png', 'run_r1.png', 'run_r2.png', 'attack_r.png',
             'attack_l.png', 'hit_l.png', 'hit_r.png', 'down.png']
    chk('武人动作帧齐全', all(not xiaoren_pix(n).isNull() for n in names))
    chk('初始血条渲染', win.hud_l.qi._cur > 0 and win.hud_r.qi._cur > 0,
        '%s / %s' % (win.hud_l.qi._cur, win.hud_r.qi._cur))
    chk('双方名字显示', bool(win.hud_l.name_lbl.text()) and bool(win.hud_r.name_lbl.text()),
        '%s vs %s' % (win.hud_l.name_lbl.text(), win.hud_r.name_lbl.text()))
    chk('站位拉开（20% / 80%）', abs(win.arena.home['R'] - win.arena.home['L']) >= 0.55,
        str(win.arena.home))
    # 推进模拟：确认移动/攻击/受击状态真的出现
    saw = {'run': False, 'attack': False, 'hit': False, 'float': False}
    for _ in range(900):
        if win.pos >= len(win.frames):
            break
        win.pos += 1
        win._sync_state(win.frames[win.pos - 1])
        win.arena.tick_anim()
        for s in ('L', 'R'):
            st = win.arena.state[s]
            if st in saw:
                saw[st] = True
        if win.arena.floats:
            saw['float'] = True
    chk('出现移动（冲刺接敌）', saw['run'], str(saw))
    chk('出现攻击姿态', saw['attack'], str(saw))
    chk('出现受击姿态', saw['hit'], str(saw))
    chk('出现伤害飘字', saw['float'], str(len(win.arena.floats)))
    chk('舞台渲染（含飘字/受击）', not win.arena.grab().toImage().isNull())
    chk('战报逐条出现', win.report.toPlainText().strip() != '', win.report.toPlainText()[:30])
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
