# -*- coding: utf-8 -*-
"""lt_b_homeland.py —— UI-05B 长尾界面·家园生活 自检（offscreen，3 屏）

3 屏（每屏 ≥3 断言：打开 / 读原版数据 / 真实模型可观测变化）：
  1. homeland_panel    家园多 tab：HomelandAttr + DiQiModel:getDiQi 地契入包 + dq 写回
  2. house_skin_panel  装修/皮肤：ChangeHouseSkin:fetchSkinThemeData / useUI / buyUI
                       + HouseSkin:getSkinId / getBackgroundLayerConfig
  3. homeland_life_panel 生活产出/派遣：FurnitureModel:dinner 改角色 jing；
                       DispatchTaskManager:initTaskData / GuanJiaModel / MenKeModel 字段

模型可用性自判（本机 BootRuntime + TemporaryDirectory saves_dir，不启私服）：
  * 本地模型全部可 require 并真实调用：HomelandAttr / DiQiModel / FurnitureModel /
    ChangeHouseSkin / HouseSkin / DispatchTaskManager / GuanJiaModel / MenKeModel /
    RoleLife —— 无需 7917 私服，因此不读写 jhserver 运行期状态。
  * 皮肤两个 HTTP 端点（get_ui_theme_list / buy_ui_theme / use_ui_theme）的传输层
    在探针内临时桩（沿用 UI-03 B4 对 getMerchantStoreList 的先例，调用后还原），
    真实模型 ``ChangeHouseSkin`` 的列表解析 / 回调 / 写回逻辑全量执行。
  * 未启私服、无网络连接；grep / 方法存在仅 [辅助]，不计失败。

用法：D:/software/python/python pc_client/probes/ui/lt_b_homeland.py
"""
from __future__ import annotations

import os
import sys
import tempfile

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

HERE = os.path.dirname(os.path.abspath(__file__))          # pc_client/probes/ui
CLIENT = os.path.dirname(os.path.dirname(HERE))            # pc_client
ROOT = os.path.dirname(CLIENT)                             # fzjh_re
sys.path.insert(0, CLIENT)

from PyQt5.QtWidgets import QApplication                    # noqa: E402

FAILS = []
OKS = [0]

# 探针用固定角色档（Role:init 会补默认 Homeland 表；kongfu/defaultZhongCheng/jingMax
# 等字段需显式给出，供 DispatchTaskManager / FurnitureModel:dinner 的公式读取）
ROLE_DATA = {
    'userid': 10001, 'id': 'wanjia', 'name': '测试侠客', 'sex': '男', 'age': 30,
    'lv': 150, 'exp': 100, 'str': 30, 'dex': 20, 'con': 25, 'int': 15,
    'secStr': 10, 'secDex': 5, 'secCon': 5, 'secInt': 0,
    'neili': 500, 'neiliMax': 600, 'qi': 1000, 'qiMax': 1000,
    'jing': 100, 'jingMax': 500, 'money': 12345, 'yuanbao': 100,
    'pot': 100000, 'jindu': 5, 'kongfu': 100, 'defaultZhongCheng': 1000,
    'skills': {'jibenquanjiao': {'id': 'jibenquanjiao', 'exp': 15000}},
    'skillPrepare': {'quanjiao1': 'jibenquanjiao'},
    'equips': {}, 'items': {}, 'family': {'name': 'shaolin'},
}


def chk(label, cond, detail=''):
    if cond:
        OKS[0] += 1
        print('  [OK] ' + label, flush=True)
    else:
        FAILS.append(label)
        print('  [FAIL] %s%s' % (label, (' — ' + str(detail)) if detail != '' else ''),
              flush=True)


def aux(label, cond, detail=''):
    """辅助断言（grep / 方法存在性）：只打印，不计失败、不影响 rc。"""
    print('  [辅助] %s — %s%s' % (label, 'OK' if cond else 'N/A',
                                  (' ' + str(detail)) if (detail and not cond) else ''),
          flush=True)


def sec(t):
    print('\n--- ' + t + ' ---', flush=True)


def boot():
    """BootRuntime 全全局装配 + 固定角色档（TemporaryDirectory 隔离 saves）。"""
    from core.boot import BootRuntime
    td = tempfile.TemporaryDirectory(prefix='fz_lt_b_')
    b = BootRuntime(saves_dir=td.name)
    b.assemble()
    b.set_local_role(ROLE_DATA)
    b.load_role()
    b.L.execute('SetTime(1797687600)')
    return b, b.L, td


def quiet(L, code):
    """在静默 Lua print 的状态下执行代码（原版模型调试打印不污染探针输出）。

    返回代码 return 的值（xpcall 保护；出错抛 RuntimeError）。
    """
    from core.storage import lua_to_py
    wrapped = (
        'local __old_print = print\n'
        'print = function() end\n'
        'local __ok, __r = xpcall(function()\n' + code +
        '\nend, function(e) return debug.traceback(tostring(e), 2) end)\n'
        'print = __old_print\n'
        'return __ok, __r'
    )
    ok, val = L.execute(wrapped)
    if ok is not True:
        raise RuntimeError('Lua error: %s' % (str(val)[:600],))
    if val is None:
        return None
    return lua_to_py(val)


def scalar_dict(tbl):
    """lua_to_py 结果转纯标量 dict（跳过嵌套 table），便于面板展示与断言。"""
    if not isinstance(tbl, dict):
        return {}
    return {k: v for k, v in tbl.items() if isinstance(v, (int, float, str, bool))}


def main():
    app = QApplication.instance() or QApplication([])
    from ui.panels.homeland_panel import HomelandPanel
    from ui.panels.house_skin_panel import HouseSkinPanel
    from ui.panels.homeland_life_panel import HomelandLifePanel
    from ui.panels.asset_icon import AssetIcons

    print('== UI-05B 家园生活 3 屏自检（offscreen）==', flush=True)
    b, L, td = boot()
    role = b.role
    try:
        # ============================================================
        sec('1. homeland_panel 家园（地皮/家具/仆人/门客 多 tab + 真实模型）')
        p = HomelandPanel(role_handle=role)
        chk('家园面板可打开（offscreen）', (p.show() is None) and p.isVisible())
        tab_texts = [p.tabs_widget.tabText(i) for i in range(p.tabs_widget.count())]
        chk('4 个 tab：地皮/家具/仆人/门客',
            p.tabs() == ['land', 'furniture', 'servant', 'guest']
            and tab_texts == ['地皮', '家具', '仆人', '门客']
            and p.tabs_widget.count() == 4, (p.tabs(), tab_texts))
        tab_ok = True
        for k in p.tabs():
            p.set_tab(k)
            if p.current_tab() != k:
                tab_ok = False
        chk('4 个 tab 切换全部生效（current_tab 同步）', tab_ok)

        # 资源图标注入（AssetIcons 读 assets/index.json；无资源清空降级）
        icons = AssetIcons()
        pm = icons.icon()
        p.set_icon_pixmap(pm)
        chk('AssetIcons 可用并注入图标 pixmap',
            icons.available() and pm is not None and not p.icon_lbl.pixmap().isNull(),
            (icons.available(), pm is not None))
        with tempfile.TemporaryDirectory(prefix='fz_lt_b_noassets_') as empty_dir:
            empty = AssetIcons(assets_dir=empty_dir)
            p.set_icon_pixmap(empty.icon())
            _pm = p.icon_lbl.pixmap()
            chk('无 assets 目录时纯文本降级（图标位清空）',
                empty.available() is False and (_pm is None or _pm.isNull()))
        p.set_icon_pixmap(pm)

        # 原版 HomelandAttr：fq（已入住）注入摘要
        L.execute('''
local r = User:getRole()
r:setHomelandAttr("fq", {mid="451", status=1, dpId="changan129"})
r:setHomelandAttr("dq", {})
''')
        dq_n0 = L.execute('local n=0; for _ in pairs(User:getRole():getHomelandAttr("dq")) do n=n+1 end; return n')
        p.set_attrs({'fq_mid': L.eval('User:getRole():getHomelandAttr("fq").mid'),
                     'fq_status': L.eval('User:getRole():getHomelandAttr("fq").status'),
                     'dq_count': int(dq_n0 or 0)})
        chk('读 HomelandAttr（fq mid=451/status=1）注入面板摘要',
            p.attrs().get('fq_mid') == '451' and p.attrs().get('fq_status') == 1
            and '451' in p.summary_lbl.text() and '已入住' in p.summary_lbl.text(),
            p.summary_lbl.text())

        # 地皮 tab：原版地皮配置（DiQiModel:getDpInfoById）→ 3 条候选（含 changan129）
        lands = quiet(L, '''
local D = require("app.models.HomelandModel.DiQiModel")
local out = {}
local function add(dpId)
  local ok, info = pcall(function() return D:getDpInfoById(dpId) end)
  if ok and info then
    out[#out+1] = {dpId=tostring(info.dpId or dpId), name=tostring(info.name or ""),
                   fbId=tostring(info.fbId or "")}
  end
end
add("changan129"); add("changan029"); add("xiangyang037")
return out
''')
        lands = [scalar_dict(x) for x in (lands or [])]
        p.set_lands(lands)
        chk('地皮 tab 载入原版地皮配置（3 条，含 changan129）',
            len(lands) == 3 and p.list_for('land').count() == 3
            and p.lands()[0].get('dpId') == 'changan129'
            and bool(p.lands()[0].get('name')), p.lands())

        # 家具 tab：原版 FurnitureModel 类别名 + 家具条目
        type_cn = L.eval('require("app.models.HomelandModel.FurnitureModel.FurnitureModel"):getItypeCN(1)')
        p.set_furnitures([{'jjId': 'zhuozi001', 'name': '书桌', 'itype': 1,
                           'itypeCN': str(type_cn), 'count': 0}])
        chk('家具 tab 读原版 FurnitureModel:getItypeCN(1)="床" 并注入',
            type_cn == '床' and len(p.furnitures()) == 1
            and p.list_for('furniture').count() == 1
            and '床' in p.list_for('furniture').item(0).text(), type_cn)

        # 仆人 tab：管家招募候选（GuanJiaModel 本地生成）
        butler_raw = quiet(L, '''
local G = require("app.models.HomelandModel.HomelandRoleModel.GuanJiaModel")
G:setTraitValue(10); G:setSex("男")
return G:getRandomGuanJiaResult(10)
''')
        butler = scalar_dict(butler_raw)
        p.set_servants([butler])
        chk('仆人 tab 读 GuanJiaModel 候选（jobType=guanjia001 + 非空 name）',
            butler.get('jobType') == 'guanjia001' and bool(str(butler.get('name', '')))
            and len(p.servants()) == 1 and p.list_for('servant').count() == 1, butler)

        # 门客 tab：MenKeModel 本地 3 条候选
        guests_raw = quiet(L, '''
local M = require("app.models.HomelandModel.HomelandRoleModel.MenKeModel")
M:setMid("451"); M:setNpcId("n_ui05b"); M:setlifeTrims({})
local list = M:initEmployListInLocal()
local out = {}
for i, v in ipairs(list) do
  out[i] = {name=tostring(v.name or ""), sex=tostring(v.sex or ""),
            mobanId=tostring(v.modal or v.mobanId or ""),
            jobType=tostring(v.jobType or ""), price=tonumber(v.price) or 0}
end
return out
''')
        guests = [scalar_dict(x) for x in (guests_raw or [])]
        p.set_guests(guests)
        chk('门客 tab 读 MenKeModel 本地候选（3 条非空 name）',
            len(guests) == 3 and all(g.get('name') for g in guests)
            and p.list_for('guest').count() == 3, guests)

        # 选中地皮行 → 详情；核心按钮「领取地契」→ 原版 DiQiModel:getDiQi
        p.set_tab('land')
        sel = p.select_row('land', 0)
        chk('地皮行可选中且详情回填（changan129）',
            bool(sel) and sel.get('dpId') == 'changan129'
            and 'changan129' in p.detail.plain(), p.detail.plain()[:100])

        claims = []

        def _on_claim(dp_id):
            res = quiet(L, '''
local D = require("app.models.HomelandModel.DiQiModel")
local role = User:getRole()
local dp = "%s"
local q0 = role:getItemCount("dq_" .. dp)
D:getDiQi({dpId=dp})
local q1 = role:getItemCount("dq_" .. dp)
local dq = role:getHomelandAttr("dq")
local n = 0
for _ in pairs(dq) do n = n + 1 end
local e = dq[#dq]
return {dpId=dp, before=tonumber(q0) or 0, after=tonumber(q1) or 0,
        dqCount=n, itemId=tostring(e and e.id or ""), name=tostring(e and e.name or "")}
''' % dp_id)
            res = scalar_dict(res)
            claims.append(res)
            p.set_result('领取地契：%s → 背包 %s（%s）' % (
                res.get('itemId'), res.get('after'), res.get('name')))

        p.land_claim_requested.connect(_on_claim)
        p.btn_action.click()
        c = claims[0] if claims else {}
        chk('「领取地契」按钮发信号并调原版 DiQiModel:getDiQi',
            len(claims) == 1 and c.get('dpId') == 'changan129', claims)
        chk('地契入包 +1（dq_changan129 0→1）',
            c.get('before') == 0 and c.get('after') == 1, c)
        chk('HomelandAttr.dq 新增地契记录（模型写回）',
            c.get('dqCount') == 1 and c.get('itemId') == 'dq_changan129'
            and c.get('name') == 'HIY地契NOR', c)
        chk('面板回填领取结果', 'dq_changan129' in p.result_text(), p.result_text())
        p.close()

        # ============================================================
        sec('2. house_skin_panel 装修/皮肤（ChangeHouseSkin / HouseSkin 真实模型）')
        setup = quiet(L, '''
local CS = require("app.models.ChangeHouseSkin.ChangeHouseSkin")
local HS = require("app.models.ChangeHouseSkin.HouseSkin")
__cs = CS:create()
HttpManagerEx.getUiThemeList = function(self, cb)
  cb(200, 0, "", {canghuangling=888, usedUiId="default", list={
    {id="u1", uiId="uijiemian1", uiName="苍黄翻复", rarity=3, price=100, isBuy=1,
     buyTime=0, endTime=0, canBuy=1, type=1, button="", buttonbg=""},
    {id="u2", uiId="uijiemian2", uiName="紫气东来", rarity=2, price=200, isBuy=0,
     buyTime=0, endTime=0, canBuy=1, type=1, button="", buttonbg=""},
  }}, true)
end
__fetch_done = false
__cs:fetchSkinThemeData(function() __fetch_done = true end)
function __skin_snap()
  local out = {}
  for _, v in ipairs(__cs:getPurchasedList()) do
    out[#out+1] = {skinId=v:getSkinId(), name=v:getSkinName(), rarity=v:getRarity(),
                   price=v:getPrice(), purchased=v:getPurchased(),
                   operation=v:getOperationName()}
  end
  for _, v in ipairs(__cs:getStoreList()) do
    out[#out+1] = {skinId=v:getSkinId(), name=v:getSkinName(), rarity=v:getRarity(),
                   price=v:getPrice(), purchased=v:getPurchased(),
                   operation=v:getOperationName()}
  end
  return out
end
return {done=__fetch_done, skins=__skin_snap(),
        pur=#__cs:getPurchasedList(), store=#__cs:getStoreList(),
        cur=tostring(HS:getSkinId()), curName=__cs:getCurrencyName(),
        curNum=__cs:getCurrencyNum()}
''')
        setup = {k: (v if k != 'skins' else [scalar_dict(x) for x in v])
                 for k, v in (setup or {}).items()}
        chk('ChangeHouseSkin:fetchSkinThemeData 处理 2 套皮肤（1 已购 / 1 在售）',
            setup.get('done') is True and setup.get('pur') == 1
            and setup.get('store') == 1 and len(setup.get('skins') or []) == 2, setup)
        chk('读当前皮肤/货币字段（default / 苍黄令 888）',
            setup.get('cur') == 'default' and setup.get('curName') == '苍黄令'
            and setup.get('curNum') == 888, setup)

        p2 = HouseSkinPanel(role_handle=role)
        chk('皮肤面板可打开（offscreen）', (p2.show() is None) and p2.isVisible())
        p2.set_skins(setup.get('skins') or [])
        p2.set_current(setup.get('cur'))
        p2.set_currency(setup.get('curName'), setup.get('curNum'))
        chk('皮肤列表/当前皮肤/货币注入面板',
            len(p2.skins()) == 2 and p2.list.count() == 2
            and p2.current_skin() == 'default' and '888' in p2.currency_lbl.text(),
            (len(p2.skins()), p2.current_skin(), p2.currency_lbl.text()))

        p2.select_skin('uijiemian1')
        chk('已购皮肤可选中并在详情展示（苍黄翻复 / 使用）',
            bool(p2.selected_skin()) and p2.selected_skin().get('skinId') == 'uijiemian1'
            and '苍黄翻复' in p2.detail.plain()
            and '使用' in p2.detail.plain(), p2.detail.plain()[:120])

        use_calls = []

        def _on_use(skin_id):
            res = quiet(L, '''
local skinId = "%s"
local HS = require("app.models.ChangeHouseSkin.HouseSkin")
local before = tostring(HS:getSkinId())
local old = HttpManagerEx.useUiTheme
HttpManagerEx.useUiTheme = function(self, sid, cb)
  cb(200, 0, "", {uiId=sid}, true)
end
local done = false
__cs:useUI(skinId, function() done = true end)
HttpManagerEx.useUiTheme = old
local after = tostring(HS:getSkinId())
local cfg = HS:getBackgroundLayerConfig("MainLayer")
local cfgKeys = 0
if type(cfg) == "table" then for _ in pairs(cfg) do cfgKeys = cfgKeys + 1 end end
return {before=before, after=after, done=done,
        cfg=(type(cfg) == "table" and cfgKeys > 0), cfgKeys=cfgKeys}
''' % skin_id)
            res = scalar_dict(res)
            use_calls.append(res)
            p2.set_current(res.get('after'))
            p2.set_result('使用皮肤：%s → %s' % (skin_id, res.get('after')))

        p2.use_requested.connect(_on_use)
        p2.select_skin('uijiemian1')
        p2.btn_use.click()
        u = use_calls[0] if use_calls else {}
        chk('「使用」按钮发信号 → 原版 ChangeHouseSkin:useUI 回调完成',
            len(use_calls) == 1 and u.get('done') is True, use_calls)
        chk('HouseSkin 当前皮肤写回 default→uijiemian1',
            u.get('before') == 'default' and u.get('after') == 'uijiemian1', u)
        chk('面板回填当前皮肤与结果',
            p2.current_skin() == 'uijiemian1' and 'uijiemian1' in p2.result_text(),
            (p2.current_skin(), p2.result_text()))
        chk('HouseSkin 背景层配置可读（MainLayer）',
            u.get('cfg') is True and (u.get('cfgKeys') or 0) > 0, u)

        buy_calls = []

        def _on_buy(skin_id):
            res = quiet(L, '''
local skinId = "%s"
local old = HttpManagerEx.buyUiTheme
HttpManagerEx.buyUiTheme = function(self, sid, cb)
  cb(200, 0, "", {remove=200, uiId=sid}, true)
end
local ok = false
__cs:buyUI(skinId, function() ok = true end)
HttpManagerEx.buyUiTheme = old
return {bought=ok, cur=tonumber(__cs:getCurrencyNum()) or 0,
        pur=#__cs:getPurchasedList(), store=#__cs:getStoreList(),
        skins=__skin_snap()}
''' % skin_id)
            res = res if isinstance(res, dict) else {}
            if isinstance(res.get('skins'), list):
                res['skins'] = [scalar_dict(x) for x in res['skins']]
            buy_calls.append(res)
            p2.set_skins(res.get('skins') or [])
            p2.set_currency('苍黄令', res.get('cur'))
            p2.set_result('购买皮肤：%s 扣 200（剩余 %s）' % (skin_id, res.get('cur')))

        p2.buy_requested.connect(_on_buy)
        p2.select_skin('uijiemian2')
        p2.btn_buy.click()
        bu = buy_calls[0] if buy_calls else {}
        chk('「购买」按钮发信号 → 原版 ChangeHouseSkin:buyUI 生效（在售 1→0 / 已购 1→2）',
            len(buy_calls) == 1 and bu.get('bought') is True
            and bu.get('pur') == 2 and bu.get('store') == 0, buy_calls)
        chk('购买实扣货币 888→688 并回填面板（列表两次快照均 purchased）',
            bu.get('cur') == 688 and '688' in p2.currency_lbl.text()
            and len(p2.skins()) == 2 and all(s.get('purchased') for s in p2.skins()),
            (bu.get('cur'), p2.currency_lbl.text(), p2.skins()))
        p2.close()

        # ============================================================
        sec('3. homeland_life_panel 生活产出/派遣（FurnitureModel:dinner + 派遣/管家/门客）')
        p3 = HomelandLifePanel(role_handle=role)
        chk('生活面板可打开（offscreen）', (p3.show() is None) and p3.isVisible())

        L.execute('User:getRole():setHomelandAttr("dinner", {rate=65, lv=10, times=2, status=1})')
        from core.storage import lua_to_py
        dinner_attr = scalar_dict(lua_to_py(
            L.execute('return User:getRole():getHomelandAttr("dinner")')))
        p3.set_dinner(dinner_attr)
        chk('食盒 HomelandAttr 字段（rate=65/lv=10/times=2）注入面板',
            p3.dinner_info().get('rate') == 65 and p3.dinner_info().get('lv') == 10
            and p3.dinner_info().get('times') == 2 and '65' in p3.dinner_lbl.text(),
            p3.dinner_lbl.text())

        task = scalar_dict(quiet(L, '''
local DM = require("app.models.HomelandModel.DispatchTaskModel.DispatchTaskManager")
local role = User:getRole()
local d = DM:initTaskData(role, "renwu007")
return {taskId=tostring(d.taskId), count=tonumber(d.count),
        estFinishTime=tonumber(d.estFinishTime),
        tasktype=tostring(d.tasktype or ""), speedState=tonumber(d.speedState) or 0,
        rewardCount=(type(d.reward) == "table" and #d.reward or 0),
        successRate=tonumber(d.successRate) or 0}
'''))
        task['name'] = '派遣任务'
        p3.set_dispatches([task])
        chk('DispatchTaskManager:initTaskData 真实字段（renwu007/count≥1/est>0）',
            task.get('taskId') == 'renwu007' and (task.get('count') or 0) >= 1
            and (task.get('estFinishTime') or 0) > 0, task)
        p3.select_dispatch(0)
        chk('派遣任务行可选中并回填详情（renwu007）',
            p3.dispatch_list.count() == 1
            and bool(p3.selected_dispatch())
            and p3.selected_dispatch().get('taskId') == 'renwu007'
            and 'renwu007' in p3.detail.plain(), p3.detail.plain()[:100])

        butler = scalar_dict(quiet(L, '''
local G = require("app.models.HomelandModel.HomelandRoleModel.GuanJiaModel")
G:setTraitValue(10); G:setSex("男")
local d = G:getRandomGuanJiaResult(10)
return {jobType=tostring(d.jobType or ""), name=tostring(d.name or ""),
        sex=tostring(d.sex or ""), price=tonumber(d.price) or 0,
        price_unit=tostring(d.price_unit or ""),
        defaultZhongCheng=tonumber(d.defaultZhongCheng) or 0}
'''))
        p3.set_butler(butler)
        chk('管家模型字段（jobType=guanjia001 / price>0）注入面板',
            butler.get('jobType') == 'guanjia001' and (butler.get('price') or 0) > 0
            and bool(str(butler.get('name', '')))
            and 'guanjia001' in p3.butler_lbl.text(), p3.butler_lbl.text())

        guests_raw = quiet(L, '''
local M = require("app.models.HomelandModel.HomelandRoleModel.MenKeModel")
M:setMid("451"); M:setNpcId("n_ui05b"); M:setlifeTrims({})
local list = M:initEmployListInLocal()
local out = {}
for i, v in ipairs(list) do
  out[i] = {name=tostring(v.name or ""), sex=tostring(v.sex or ""),
            mobanId=tostring(v.modal or v.mobanId or ""),
            jobType=tostring(v.jobType or ""), price=tonumber(v.price) or 0}
end
return out
''')
        guests = [scalar_dict(x) for x in (guests_raw or [])]
        p3.set_guests(guests)
        chk('门客候选（MenKeModel 本地 3 条）注入面板',
            len(guests) == 3 and all(g.get('name') for g in guests)
            and p3.guest_list.count() == 3, guests)

        # 核心按钮：生活产出（食盒）→ 原版 FurnitureModel:dinner 改角色 jing 属性
        dinner_calls = []

        def _on_dinner():
            res = scalar_dict(quiet(L, '''
local F = require("app.models.HomelandModel.FurnitureModel.FurnitureModel")
local role = User:getRole()
local j0 = role:getAttr("jing")
local r = F:dinner(nil)
local j1 = role:getAttr("jing")
local d = role:getHomelandAttr("dinner")
return {jing0=tonumber(j0) or 0, jing1=tonumber(j1) or 0,
        name=tostring(r and r.name or ""), value=tonumber(r and r.value) or 0,
        times=tonumber(d and d.times) or 0, rate=tonumber(r and r.rate) or 0}
'''))
            dinner_calls.append(res)
            merged = dict(dinner_attr)
            merged['times'] = res.get('times')
            p3.set_dinner(merged)
            p3.set_result('生活产出：%s +%s（jing %s→%s，剩余 %s 次）' % (
                res.get('name'), res.get('value'), res.get('jing0'),
                res.get('jing1'), res.get('times')))

        p3.dinner_requested.connect(_on_dinner)
        p3.btn_dinner.click()
        dc = dinner_calls[0] if dinner_calls else {}
        chk('生活产出按钮 → 原版 FurnitureModel:dinner 返回「精力增加」',
            len(dinner_calls) == 1 and dc.get('name') == '精力增加'
            and (dc.get('value') or 0) > 0, dinner_calls)
        chk('食盒产出改变角色 jing 属性可观测（增量 == value）',
            (dc.get('jing1') or 0) > (dc.get('jing0') or 0)
            and (dc.get('value') or 0) == (dc.get('jing1') or 0) - (dc.get('jing0') or 0),
            dc)
        chk('食盒次数扣减 2→1 并回填面板结果',
            dc.get('times') == 1 and '精力增加' in p3.result_text()
            and 'jing' in p3.result_text(), (dc, p3.result_text()))

        disp = []
        p3.dispatch_requested.connect(lambda tid: disp.append(tid))
        p3.select_dispatch(0)
        p3.btn_dispatch.click()
        chk('派遣按钮发信号（renwu007）', disp == ['renwu007'], disp)

        # ---- 辅助（不计失败） ----
        aux('RoleLife:getLifeTitle("shenshi001") 可读',
            L.execute('local t = require("app.models.HomelandModel.RoleLife"):getLifeTitle("shenshi001"); return t == "寻药救母"') is True)
        aux('私服契约 homeland_land 端点存在（grep）',
            'bidding_land' in open(os.path.join(ROOT, 'jhserver', 'fz_api', 'homeland_land.py'),
                                   encoding='utf-8').read())
        aux('私服契约 homeland_furniture 端点存在（grep）',
            'putin_furniture' in open(os.path.join(ROOT, 'jhserver', 'fz_api', 'homeland_furniture.py'),
                                      encoding='utf-8').read())
        aux('私服契约 homeland_person 端点存在（grep）',
            'add_employee' in open(os.path.join(ROOT, 'jhserver', 'fz_api', 'homeland_person.py'),
                                   encoding='utf-8').read())
        aux('私服契约 inherit_skin 皮肤端点存在（grep）',
            'use_ui_theme' in open(os.path.join(ROOT, 'jhserver', 'fz_api', 'inherit_skin.py'),
                                   encoding='utf-8').read())
        p3.close()
    finally:
        td.cleanup()

    print('\nRESULT: %s（%d 项通过 / %d 项失败）' % (
        'PASS' if not FAILS else 'FAIL', OKS[0], len(FAILS)), flush=True)
    if FAILS:
        print('FAILED:', FAILS, flush=True)
    return 0 if not FAILS else 1


if __name__ == '__main__':
    sys.exit(main())
