# -*- coding: utf-8 -*-
"""pc_client/core/boot.py —— 启动/登录链（owner: core，CORE-06）

目标：headless 复现原版启动链到「Role 就绪」：
    运行时装配 → Loader 全局注入（loadBase + loadCustom）→ 私服握手 exchange_publickey
    → 启动闸门（checkUpdate/getMd5List/getWebConfig/get_partition_list2/get_token/get_time）
    → download_user_file_2 下载存档 → User:loadRole → 打印 final_attr('atk')/lv/name。

关键（CORE-06 打通）：
  1. 补齐 Game 桩的 getDomain/getPlatformId/getVersion/getChannelId/getPackageId/isTesting
     （60_bus.lua）—— 原版 BaseHttp.init()/HttpManager 在 require 期就调 Game:getDomain()。
  2. socket 注册进 package.loaded（60_bus.lua）—— 原版 app/Definition.lua:1 `require("socket")`。
  3. device 全局（10_cc.lua）—— Definition.lua:695 读 device.platform。
  4. 按 Loader.lua 顺序注入全局（本文件 load_loader_globals），完整 Role:init() 才能跑通。
     shim 已提供的（DataBase/User/md5/luaTableEncode/JMForLua/Helper/inherit/协程池…）不重复注入，
     只补缺失的（Definition/scheduler/GameChannelContext/Decorator/Collection/HttpManagerEx/
     Skill/Item/Role/Map/ShenBingEffct…）。

加载失败的全局会收集到 `gaps`（report_gaps 可汇总写 reports/shim_gaps.md），不阻断主链。

用法：
    from core.boot import BootRuntime, boot
    b = boot()                    # 默认官方 assets + 本地最小角色档
    b.summary()                   # 打印角色摘要
    b = boot(network=True)        # 走真实私服（127.0.0.1:7900 需先起）

自检：D:/software/python/python pc_client/probes/boot/run.py
"""
from __future__ import annotations

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CLIENT_DIR = os.path.dirname(HERE)
ROOT = os.path.dirname(CLIENT_DIR)
if CLIENT_DIR not in sys.path:
    sys.path.insert(0, CLIENT_DIR)

from core.loader import create_runtime  # noqa: E402
from core.storage import Storage, py_to_lua, open_runtime  # noqa: E402

DEFAULT_ASSETS = os.path.join(ROOT, 'apk_official_decrypted', 'assets').replace('\\', '/')
DEFAULT_NET_ROOT = 'http://127.0.0.1:7900/'

# 最小角色档（纯数据；Role:init 会补默认值）
MINIMAL_ROLE_DATA = {
    'userid': 10001, 'id': 'wanjia', 'name': '测试侠客', 'sex': '男', 'age': 30,
    'lv': 50, 'exp': 15748,
    'str': 30, 'dex': 20, 'con': 25, 'int': 15,
    'secStr': 10, 'secDex': 5, 'secCon': 5, 'secInt': 0,
    'neili': 500, 'neiliMax': 600, 'qi': 800, 'qiMax': 1000,
    'jing': 100, 'jingMax': 100, 'money': 12345, 'yuanbao': 100, 'pot': 100000,
    'skills': {
        'jibenquanjiao': {'id': 'jibenquanjiao', 'exp': 15000},
        'haotianzhang': {'id': 'haotianzhang', 'exp': 12000},
    },
    'skillPrepare': {'quanjiao1': 'haotianzhang'},
    'equips': {}, 'items': {}, 'family': {'name': 'youxia'},
}

# Loader:loadCustom 的 requireTab（只列 shim 未覆盖、headless 下可加载的核心全局）
#   每个元素 (全局名, 模块名, post_hook)；post_hook 可选（如 Skill 需 init、Map 需 create+init）
LOADER_GLOBALS = [
    ('MainLogSystem', 'app.models.LogSystem.LogSystem', None),
    ('Record', 'app.models.Record.Record', None),
    ('GameConst', 'app.models.game.GameConst', None),
    ('Skill', 'app.models.skill.Skill', 'init'),
    ('ShenBingDesc', 'app.models.ShenBing.ShenBingDesc', 'init'),
    ('Item', 'app.models.item.Item', None),
    ('MonitorPool', 'app.models.MonitorPool.MonitorPool', None),
    ('OperationFactory', 'app.models.OperationModel.OperationFactory', None),
    ('RoleBuff', 'app.models.role.RoleBuff', None),
    ('Role', 'app.models.role.Role', None),
    ('Npc', 'app.models.npc.Npc', None),
    ('ShenBingEffct', 'app.models.ShenBing.ShenBingEffct', None),
    ('Map', 'app.models.map.Map', 'create_init'),
    ('MapPVP', 'app.models.map.MapPVP', None),
    ('MapPVPRoles', 'app.models.map.MapPVPRoles', None),
    ('Account', 'app.models.account.Account', None),
    ('TransCheck', 'app.models.transCheck.TransCheck', None),
    ('Order', 'app.models.order.Order', None),
    ('StateMachine', 'app.extends.StateMachine', None),
    ('FunctionManager', 'app.extends.FunctionManager', None),
    ('Family', 'app.models.family.Family', None),
    ('Formula', 'app.models.formula.Formula', None),
    ('Task', 'app.models.task.Task', None),
    ('Teacher', 'app.models.teacher.Teacher', None),
    ('OfflineProfit', 'app.models.OfflineProfit.OfflineProfit', 'init'),
    ('Statistics', 'app.models.statistics.Statistics', None),
]


class BootRuntime:
    """装配运行时 + 注入 Loader 全局 + 走启动链。"""

    def __init__(self, assets=None, saves_dir=None, net_root=None, silent=False):
        self.assets = (assets or DEFAULT_ASSETS).replace('\\', '/')
        self.saves_dir = saves_dir
        self.net_root = net_root or DEFAULT_NET_ROOT
        self.gaps = []  # [(global_name, module, error)]
        self.steps = []  # [(label, ok, detail)]
        self.role = None
        self.L = None
        self.g = None
        self.st = None
        self.net = None

    # ------------------------------------------------------------------ 装配
    def _step(self, label, ok, detail=''):
        self.steps.append((label, bool(ok), detail))

    def load_loader_globals(self):
        """按 Loader.lua 顺序注入缺失全局；失败记入 self.gaps 不阻断。"""
        L, g = self.L, self.g
        R = g.require

        def _try(name, mod, hook):
            try:
                v = R(mod)
                if hook == 'init':
                    v.init(v)
                elif hook == 'create_init':
                    v = v.create()
                    v.init(v)
                g[name] = v
                self._step('global ' + name, True)
            except Exception as e:  # noqa: BLE001
                self.gaps.append((name, mod, str(e)[:300]))
                self._step('global ' + name, False, str(e)[:160])

        # loadBase 里 shim 未覆盖的核心全局
        _try('Definition', 'app.Definition', None)  # EMPTY_FUNC / 常量 / 时间函数
        # Definition.lua:650/666 会把 00_env 的 no-op RichPrint/PopText 覆盖成 UI 版
        # （PopText → require app.Resource → 缺 Layer/PartUI/PartUI.lua 直接崩；R1/R14 共同缺口）
        # → headless 下恢复静默语义；PopYuanBaoBuyItemLayer 仅元宝不足分支调用，无头同样静默。
        L.execute('PopText = function() end; RichPrint = function() end; '
                  'if PopYuanBaoBuyItemLayer == nil then PopYuanBaoBuyItemLayer = function() end end')
        _try('scheduler', 'app.controllers.scheduler', None)
        _try('Observable', 'app.extends.observable.Observable', None)  # Loader.lua:256（BaseMap:ctor 等）
        # BaseHttp 上报链索引全局 LogSystem（mod_task/mod_activity/mod_homeland/mod_biwu 共同缺口）
        _try('LogSystem', 'app.models.LogSystem.LogSystem', None)
        # DreamSystem:createMap 索引全局 AchievementSystem（mod_challenge 缺口）
        _try('AchievementSystem', 'app.models.AchievementSystem.AchievementSystem', None)
        _try('GameChannelContext', 'app.models.GameChannels.GameChannelContext', None)
        _try('Decorator', 'app.Decorator', None)
        _try('Collection', 'app.models.collection.Collection', None)
        _try('HttpManagerEx', 'app.extends.Http.HttpManager', None)
        # loadCustom 的 requireTab
        for name, mod, hook in LOADER_GLOBALS:
            _try(name, mod, hook)
        # ---- CORE-08：合并 mod_meridian / mod_biwu 剩余公共缺口（headless 静默/桩）----
        # 用 L.execute 而非 g 赋值：确保写在 Lua 全局表（探针此前用 g.X=... 本地兜底的同一位置）。
        L.execute('''
        -- [mod_meridian] 冲穴随机事件：Audio / XingZhenEffects 静默哑对象
        if type(rawget(_G, "Audio")) ~= "table" then
            Audio = { stopAllEffects = function() end, playEffect = function() end }
        else
            if Audio.stopAllEffects == nil then Audio.stopAllEffects = function() end end
            if Audio.playEffect == nil then Audio.playEffect = function() end end
        end
        if type(rawget(_G, "XingZhenEffects")) ~= "table" then
            XingZhenEffects = { removeZouxueEffectByKey = function() end }
        elseif XingZhenEffects.removeZouxueEffectByKey == nil then
            XingZhenEffects.removeZouxueEffectByKey = function() end
        end
        -- [mod_meridian] Record 写档链：DataBase:getLuaTable/setLuaTable 内存实现
        --   原版 DataBase 已有真实实现（CORE-01）；仅在缺失时补内存桩，不覆盖。
        if type(rawget(_G, "DataBase")) == "table" then
            if DataBase.getLuaTable == nil then
                DataBase.__pc_lua_tables = DataBase.__pc_lua_tables or {}
                function DataBase:getLuaTable(key) return self.__pc_lua_tables[key] end
            end
            if DataBase.setLuaTable == nil then
                DataBase.__pc_lua_tables = DataBase.__pc_lua_tables or {}
                function DataBase:setLuaTable(key, tb) self.__pc_lua_tables[key] = tb end
            end
        end
        -- [mod_meridian] HttpManagerEx:addRecordCount 上报桩（原版已有则不覆盖）
        if type(rawget(_G, "HttpManagerEx")) == "table" and HttpManagerEx.addRecordCount == nil then
            function HttpManagerEx:addRecordCount() end
        end
        -- [mod_biwu] BaseHttp.lua:200 Game:isNeedNewEncript() / HttpManager.isNeedNewEncript
        --   无头统一返回 false → 走原有 JMForLua 默认加密路径。
        if type(rawget(_G, "Game")) == "table" and Game.isNeedNewEncript == nil then
            function Game:isNeedNewEncript() return false end
        end
        if type(rawget(_G, "HttpManager")) == "table" and HttpManager.isNeedNewEncript == nil then
            function HttpManager:isNeedNewEncript() return false end
        end
        ''')

    def assemble(self):
        """装配运行时 + 真实存储 + 注入 Loader 全局。"""
        L, st = open_runtime(assets=self.assets, saves_dir=self.saves_dir)
        self.L, self.st = L, st
        self.g = g = L.globals()
        # 私服地址（Game 桩 getDomain 已默认回 127.0.0.1:7900；此处显式固化）
        if self.net_root:
            try:
                g.Game.setDomain(g.Game, self.net_root)
            except Exception:  # noqa: BLE001
                pass
        self.load_loader_globals()
        return L

    # ------------------------------------------------------------------ 存档
    def set_local_role(self, role_data=None):
        """把角色档写进 DataBase（等价原版 download_user_file_2 后的 DataBase:setRoleData）。"""
        data = role_data or MINIMAL_ROLE_DATA
        DB = self.g.DataBase
        DB['setRoleData'](DB, py_to_lua(self.L, data))
        return data

    def load_role(self):
        """User:loadRole（完整 Role:init），返回 Role。"""
        U = self.g.User
        U.loadRole(U)
        self.role = U.getRole(U)
        return self.role

    # ------------------------------------------------------------------ 网络
    def handshake(self):
        """走 core.net 的 exchange_publickey 握手（JHHU02 解会话钥）。"""
        from core.net import NetRuntime
        self.net = NetRuntime(self.L, base_url=self.net_root)
        self.net.attach(self.L)
        try:
            r = self.net.handshake()
            self._step('handshake exchange_publickey', True, 'keys=%d' % r.get('keys_registered', 0))
            return r
        except Exception as e:  # noqa: BLE001
            self._step('handshake exchange_publickey', False, str(e)[:200])
            self.gaps.append(('exchange_publickey', 'core.net.handshake', str(e)[:300]))
            raise

    def startup_gate(self):
        """启动闸门：get_token/get_time/getWebConfig/get_partition_list2 等（FZJH03 解密）。"""
        import json as _json
        net = self.net
        base = self.net_root.rstrip('/')
        gate_urls = [
            ('get_token', base + '/api/v5/get_token'),
            ('get_time', base + '/api/v5/get_time'),
            ('getWebConfig', base + '/api/v5/getWebConfig'),
            ('get_partition_list2', base + '/api/v5/get_partition_list2'),
        ]
        results = {}
        for name, url in gate_urls:
            try:
                status, text, _h, err = net.request_sync('GET', url)
                if err:
                    self._step('gate ' + name, False, err[:160])
                    continue
                plain = net.decrypt(text) if text else ''
                doc = _json.loads(plain) if plain else {}
                ok = status == 200 and int(doc.get('errcode') or 0) == 0
                results[name] = doc
                self._step('gate ' + name, ok, 'errcode=%s' % doc.get('errcode'))
            except Exception as e:  # noqa: BLE001
                self._step('gate ' + name, False, str(e)[:160])
        return results

    # ------------------------------------------------------------------ 主流程
    def run(self, role_data=None, network=False):
        """完整启动链。network=False 用本地角色档；True 走真实私服下载。"""
        self.assemble()
        if network:
            self.handshake()
            self.startup_gate()
            self.download_role()
        else:
            self.set_local_role(role_data)
        self.load_role()
        return self.role

    def download_role(self):
        """download_user_file_2 → 解密 → DataBase:setRoleData。"""
        import json as _json
        net = self.net
        base = self.net_root.rstrip('/')
        url = base + '/api/v5/download_user_file_2'
        try:
            status, text, _h, err = net.request_sync('GET', url)
            if err or status != 200:
                self._step('download_user_file_2', False, 'status=%s err=%s' % (status, err))
                raise RuntimeError('download_user_file_2 failed: status=%s err=%s' % (status, err))
            plain = net.decrypt(text)
            doc = _json.loads(plain)
            if int(doc.get('errcode') or 0) != 0:
                self._step('download_user_file_2', False, 'errcode=%s（无存档）' % doc.get('errcode'))
                raise RuntimeError('download_user_file_2 errcode=%s' % doc.get('errcode'))
            # 接口差异：download_user_file_2 的 data 是 JHHU02/FZJH03 二次加密串
            # （hex("FZJH03") = 465a4a483033 开头），需再 net.decrypt 一次才是 [{role}]。
            # 明文字符串 / 已是 list 保持原兼容（对齐 core/e2e.py login_download）。
            data = doc.get('data')
            if isinstance(data, str) and data.startswith('465a4a483033'):
                data = net.decrypt(data)
            arr = _json.loads(data) if isinstance(data, str) else data
            role_data = arr[0] if isinstance(arr, list) and arr else (arr if isinstance(arr, dict) else None)
            if not isinstance(role_data, dict):
                self._step('download_user_file_2', False, 'role_data 非对象')
                raise RuntimeError('download_user_file_2 返回非法角色档')
            DB = self.g.DataBase
            DB['setRoleData'](DB, py_to_lua(self.L, role_data))
            self._step('download_user_file_2', True, 'userid=%s lv=%s' % (role_data.get('userid'), role_data.get('lv')))
            return role_data
        except Exception as e:  # noqa: BLE001
            self._step('download_user_file_2', False, str(e)[:160])
            raise

    # ------------------------------------------------------------------ 摘要
    def summary(self):
        """打印角色摘要（atk/lv/name），返回 dict。"""
        r = self.role
        if r is None:
            return {}
        out = {
            'name': r['name'],
            'lv': r['getLv'](r),
            'exp': r['getExp'](r),
            'atk': r['getFinalAttr'](r, 'atk'),
        }
        return out

    def report_gaps(self):
        """未实现 shim 汇总（写 reports/shim_gaps.md）。"""
        lines = ['# shim 缺口汇总（CORE-06 启动链）', '']
        lines.append('> 生成方式：`core/boot.py` 注入 Loader 全局时逐条 require，失败即记录。')
        lines.append('')
        if not self.gaps:
            lines.append('（无缺口——全部 Loader 全局加载成功）')
        else:
            lines.append('| # | 全局/接口 | 模块/触发点 | 错误 |')
            lines.append('|---|-----------|-------------|------|')
            for i, (name, mod, err) in enumerate(self.gaps, 1):
                lines.append('| %d | `%s` | `%s` | %s |' % (i, name, mod, err.replace('\n', ' ')))
        return '\n'.join(lines)


def boot(assets=None, saves_dir=None, role_data=None, network=False, net_root=None):
    """便捷入口：装配 + 启动 + 返回 BootRuntime。"""
    b = BootRuntime(assets=assets, saves_dir=saves_dir, net_root=net_root)
    b.run(role_data=role_data, network=network)
    return b


if __name__ == '__main__':
    b = boot(saves_dir=os.path.join(CLIENT_DIR, 'saves'))
    s = b.summary()
    print('name=%s lv=%s exp=%s atk=%.6f' % (s['name'], s['lv'], s['exp'], s['atk']))
    for label, ok, detail in b.steps:
        print('  [%s] %s %s' % ('OK' if ok else 'FAIL', label, detail))
    if b.gaps:
        print('\n未加载全局 (%d):' % len(b.gaps))
        for name, mod, err in b.gaps:
            print('  - %s (%s): %s' % (name, mod, err[:120]))
    print('\nRESULT:', 'PASS' if b.role is not None else 'FAIL')
    sys.exit(0 if b.role is not None else 1)
