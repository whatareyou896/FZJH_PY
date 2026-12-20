# -*- coding: utf-8 -*-
"""ui/game_host.py —— UI-06A 游戏宿主（GameHost）

把 BootRuntime 的完整启动链（装配 → 握手 → 启动闸门 → 建角/登录 →
download_user_file_2 → loadRole）封装成 GUI 可用的宿主，暴露：
  - role_handle / role / L / net / b
  - status：'online'（真实私服登录）/ 'local'（无网络本地档降级）/ 'error'
  - call_lua(code)、refresh_all()（真实角色摘要）
  - post_to_main(fn, *args)：跨线程回 Qt 主线程

网络严格只连 127.0.0.1:7900（net_root 校验 + 拒绝其它 host）。
所有模型调用走原版（BootRuntime/RoleHandle），不重写业务逻辑。
"""
from __future__ import annotations

import copy
import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))          # pc_client/ui
PC_CLIENT = os.path.dirname(_HERE)                           # pc_client/
if PC_CLIENT not in sys.path:
    sys.path.insert(0, PC_CLIENT)

LOCAL_ROOT = 'http://127.0.0.1:7900/'


class GameHost:
    """GUI 宿主：真实私服登录链 + 本地档降级。"""

    def __init__(self, assets=None, saves_dir=None, net_root=LOCAL_ROOT,
                 name='测试侠客', auto_login=True):
        self.net_root = (net_root or LOCAL_ROOT).rstrip('/') + '/'
        if not self._is_local(self.net_root):
            raise ValueError('GameHost 只连本机私服 127.0.0.1:7900，拒绝 %s' % self.net_root)
        self.assets = assets
        self.saves_dir = saves_dir
        self.name = name
        self.status = 'init'          # init/online/local/error
        self.detail = ''
        self.b = self.L = self.net = None
        self.role = None
        self.role_handle = None
        self._connected = False
        self._steps = []
        if auto_login:
            self.start()

    @staticmethod
    def _is_local(root):
        return ('127.0.0.1' in root or 'localhost' in root) and ':7900' in root

    # ---- 启动链 ----
    def start(self):
        """装配 + 握手 + 启动闸门 + 登录建角 + loadRole；无网络降级本地档。"""
        from core.boot import BootRuntime
        from core.loop import MainLoop
        from role_host import RoleHandle
        try:
            self.b = BootRuntime(assets=self.assets, saves_dir=self.saves_dir,
                                 net_root=self.net_root)
            self.b.assemble()
            self.L = self.b.L
            self.net = self.b.net
            self.loop = MainLoop(self.L)
            self._steps.append(('assemble', True))
            # 握手 + 闸门（网络）
            self.b.handshake()
            self.net = self.b.net
            self.b.startup_gate()
            self._connected = True
            self._steps.append(('handshake+gate', True))
            # 登录：优先下载已有角色，无档则 create_role 建号
            ok = self._login_or_create()
            if not ok:
                raise RuntimeError('登录/建角失败')
            self.status = 'online'
            self.detail = '真实私服 127.0.0.1:7900 登录'
        except Exception as exc:  # noqa: BLE001  无网络降级本地档
            self.detail = '%s: %s' % (type(exc).__name__, str(exc)[:180])
            self._steps.append(('network', False, self.detail))
            self._fallback_local()
        # 包装 RoleHandle
        if self.role is not None:
            self.role_handle = RoleHandle(self.b, self.role)
        return self.status

    def _login_or_create(self):
        """download_user_file_2（有档）→ 无档则 create_role 建号 → load_role。"""
        import json as _json
        L, net = self.L, self.net
        base = self.net_root.rstrip('/')
        # 1) 尝试下载已有角色
        try:
            self.b.download_role()
            self.b.load_role()
            self.role = self.b.role
            self._steps.append(('download_role', True))
            return True
        except Exception:  # noqa: BLE001  无档 → 建号
            self._steps.append(('download_role', False, '无档，走建号'))
        # 2) create_role 建号（FZJH03 加密空 body）
        try:
            empty_enc = L.eval('JMForLua:encrypt(json.encode({}), "FZJH03")')
            status, text, _h, err = net.request_sync('POST', base + '/api/v5/create_role',
                                                      body=empty_enc)
            if err:
                raise RuntimeError('create_role: %s' % err)
            doc = _json.loads(net.decrypt(text))
            uid = int(doc.get('data', {}).get('userid') or 0)
            if not uid:
                raise RuntimeError('create_role 无 userid: %s' % str(doc)[:120])
            save = copy.deepcopy(self._minimal_save())
            save['userid'] = uid
            save['name'] = self.name
            self.b.set_local_role(save)
            self.b.load_role()
            self.role = self.b.role
            self._steps.append(('create_role', True, 'userid=%s' % uid))
            return True
        except Exception as exc:  # noqa: BLE001
            self._steps.append(('create_role', False, str(exc)[:160]))
            return False

    def _minimal_save(self):
        from core.boot import MINIMAL_ROLE_DATA
        return MINIMAL_ROLE_DATA

    def _fallback_local(self):
        """无网络：本地最小档装配 + loadRole，status='local'。"""
        from core.boot import BootRuntime
        try:
            self.b = BootRuntime(assets=self.assets, saves_dir=self.saves_dir,
                                 net_root=self.net_root)
            self.b.assemble()
            self.L = self.b.L
            self.b.set_local_role()
            self.b.load_role()
            self.role = self.b.role
            self.status = 'local'
            self._steps.append(('local_fallback', True))
        except Exception as exc:  # noqa: BLE001
            self.status = 'error'
            self.detail = '%s: %s' % (type(exc).__name__, str(exc)[:180])
            self._steps.append(('local_fallback', False, self.detail))

    # ---- GUI 接口 ----
    def call_lua(self, code):
        """执行 Lua 语句块（真实运行时）。"""
        if self.L is None:
            raise RuntimeError('GameHost 未装配')
        return self.L.execute(code)

    def eval_lua(self, expr):
        if self.L is None:
            raise RuntimeError('GameHost 未装配')
        return self.L.eval(expr)

    def refresh_all(self):
        """真实角色摘要（供 HUD/属性/背包回填）。"""
        if self.role_handle is None:
            return {}
        rh = self.role_handle
        try:
            atk = rh.final_attr('atk')
            return {
                'name': str(rh.attr('name')),
                'lv': int(rh.get_lv()),
                'exp': float(rh.get_exp()),
                'atk': 0 if atk is None else float(atk),
                'money': float(rh.attr('money') or 0),
                'yuanbao': float(rh.attr('yuanbao') or 0),
                'status': self.status,
            }
        except Exception as exc:  # noqa: BLE001
            return {'status': self.status, 'error': str(exc)[:120]}

    def post_to_main(self, fn, *args):
        """跨线程回 Qt 主线程执行；无 QApplication 时直接调用。"""
        try:
            from PyQt5.QtCore import QTimer
            from PyQt5.QtWidgets import QApplication
            if QApplication.instance() is not None:
                QTimer.singleShot(0, lambda: fn(*args))
                return True
        except Exception:  # noqa: BLE001
            pass
        fn(*args)
        return False

    def state(self):
        return {'status': self.status, 'detail': self.detail,
                'connected': self._connected, 'steps': list(self._steps),
                'summary': self.refresh_all()}
