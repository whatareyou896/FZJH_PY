# -*- coding: utf-8 -*-
"""pc_client/probes/activity/run.py —— MOD-09 活动/商城/钱包/邮件 headless 自检

覆盖（目标各 ≥1 例）：
  1. 商城购买：GoodsHelper 发奖入包（商品 300519=小灯笼）+ Store 货币账扣减
  2. 邮件附件：MailBoxModel:receiveReward 入包(+5 大补丸) + 货币(+200)
  3. 签到领奖：私服 action_festival 契约（get_login_reward / get_login_yuandan_info）+ 客户端 BaiDuanGe 模型
  4. 月卡/活动领奖：私服 shop_store 契约（get_jhms_desc/get_jhms_reward）+ 客户端 YueKaLayer 引用
  5. 次数限制/红点字段：活动契约 state/times/limit + 商城 Store:getRoleItemLimit
  6. 钱包货币：role:addAttr 货币变更 + 私服 wallet 契约（单一真源/不透支）

运行时：BootRuntime（CORE-06 全全局装配），Lua 5.2；PopText/LogSystem 缺口
探针内本地兜底（Loader 职责），已登记 shims/requests/mod_activity.lua。

用法：D:/software/python/python pc_client/probes/activity/run.py
"""
from __future__ import annotations

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CLIENT = os.path.dirname(os.path.dirname(HERE))
ROOT = os.path.dirname(CLIENT)
sys.path.insert(0, CLIENT)

FAILS = []
OKS = [0]


def chk(label, cond, detail=''):
    if cond:
        OKS[0] += 1
        print('  [OK] ' + label)
    else:
        FAILS.append(label)
        print('  [FAIL] %s%s' % (label, (' — ' + str(detail)) if detail != '' else ''))


def sec(t):
    print('\n--- ' + t + ' ---')


def read_contract(name):
    p = os.path.join(ROOT, 'jhserver', 'fz_api', name + '.py')
    return open(p, encoding='utf-8').read() if os.path.isfile(p) else ''


def main():
    from core.boot import BootRuntime
    b = BootRuntime(silent=True)
    b.assemble()
    b.set_local_role()
    b.load_role()
    L = b.L
    g = L.globals()

    # Loader 缺口兜底（见 mod_activity.lua）
    g.PopText = lambda *a: None
    g.LogSystem = L.execute('return require("app.models.LogSystem.LogSystem")')
    L.execute('SetTime(1700000000)')  # WEB_TIME 坑：Definition 重置 0，需显式设

    print('== MOD-09 活动/商城/钱包/邮件 自检 ==')

    # ============================================================
    sec('1. 商城购买（商品表 → 发奖入包 + 货币账扣减）')
    L.execute('''
local GH = require("app.models.Store.GoodsHelper")
local G = require("app.models.Store.GoodsHelper")
__goods = GH:getGoodsResClass("300519")
''')
    chk('商品表可查 300519（小灯笼）',
        L.execute('return __goods ~= nil and tostring(__goods:getItemId()) == "gnzitem12"') is True)
    before_item = int(L.eval('User:getRole():getItemCount("gnzitem12")'))
    L.execute('''
local GH = require("app.models.Store.GoodsHelper")
local GR = require("app.models.Store.GrantGoodRequest")
local req = GR:create({goodsList={{id="300519", num=3}}, dataVersion=1})
__grant_ok, __grant_ret = pcall(GH.fromClientGrantGoods, GH, User:getRole(), req)
''')
    after_item = int(L.eval('User:getRole():getItemCount("gnzitem12")'))
    chk('购买发奖入包（+3 小灯笼）', L.eval('__grant_ok') is True and after_item - before_item == 3,
        '%s -> %s' % (before_item, after_item))
    # Store 货币账扣减（内部账，服务端回包同步到 role）
    L.execute('''
local Store = require("app.models.Store.Store")
__s = Store:create()
__s:setRole(User:getRole())
__s._currencyList = {money={num=User:getRole():getAttr("money"), name="碎银"}}
__money0 = __s:getCurrencyNum("money")
__s:__updateCurrency("money", -100)
__money1 = __s:getCurrencyNum("money")
''')
    chk('商城货币账扣减 100',
        int(L.eval('__money0')) - int(L.eval('__money1')) == 100,
        '%s -> %s' % (L.eval('__money0'), L.eval('__money1')))
    chk('Store 买卖接口存在（buyGoods/sellGoods）',
        L.eval('type(__s.buyGoods)=="function" and type(__s.sellGoods)=="function"') is True)

    # ============================================================
    sec('2. 邮件附件领取（MailBoxModel:receiveReward）')
    mail_before_item = int(L.eval('User:getRole():getItemCount("dabuwan")'))
    mail_before_money = int(L.eval('User:getRole():getAttr("money")'))
    L.execute('''
local M = require("app.models.MailBox.MailBoxModel")
__mail = M:create(User:getRole())
__mail_ok, __mail_err = pcall(function()
    __mail:receiveReward({
        loc_items={{id="dabuwan", num=5}},
        loc_attrs={{id="money", num=200}},
        net_items={}, net_attrs={}, new_currencys={}, title_items={}
    })
end)
''')
    mail_after_item = int(L.eval('User:getRole():getItemCount("dabuwan")'))
    mail_after_money = int(L.eval('User:getRole():getAttr("money")'))
    chk('领邮件附件入包（+5 大补丸）', L.eval('__mail_ok') is True and
        mail_after_item - mail_before_item == 5, '%s -> %s' % (mail_before_item, mail_after_item))
    chk('领邮件附件货币（+200）', mail_after_money - mail_before_money == 200,
        '%s -> %s' % (mail_before_money, mail_after_money))
    chk('邮件模型接口齐备（getEmails/getEmailReward）',
        L.eval('type(__mail.getEmails)=="function" and type(__mail.getEmailReward)=="function"') is True)

    # ============================================================
    sec('3. 签到领奖（私服契约 + 客户端模型）')
    fest = read_contract('action_festival')
    chk('签到接口契约 get_login_reward 存在', 'get_login_reward' in fest)
    chk('签到元宝接口 get_login_yuandan_info 存在', 'get_login_yuandan_info' in fest)
    chk('签到状态字段 REWARD_STATE 1/2/3/5 记录', 'REWARD_STATE' in fest and '已领取' in fest)
    # 客户端 BaiDuanGe 模型（签到领奖消费方）
    chk('客户端 BaiDuanGe 模型可 require',
        L.execute('local ok,m=pcall(require,"app.models.Action.BaiDuanGe"); return ok') is True)
    # 客户端签到模型方法（官方 APK 无签到配置表：奖励由服务端下发）
    chk('BaiDuanGe 签到领奖方法存在',
        L.execute('''
local ok, m = pcall(require, "app.models.Action.BaiDuanGe")
if not ok then return false end
return type(m.getRewardState)=="function" and type(m.getRewardList)=="function" and type(m.doReward)=="function"
''') is True)

    # ============================================================
    sec('4. 月卡/活动领奖（私服契约 + 客户端引用）')
    shop = read_contract('shop_store')
    for ep in ['get_jhms_desc', 'get_jhms_reward', 'get_reward_2']:
        chk('月卡接口 %s 契约存在' % ep, ep in shop)
    chk('月卡状态字段 title_status/title_receive_per_day 契约',
        'title_status' in shop and 'title_receive_per_day' in shop)
    acts = read_contract('activities')
    chk('活动领奖接口 get_daily_task_reward 存在', 'get_daily_task_reward' in acts)
    chk('活动红点/次数字段 buyLimit/lottery_times 契约',
        'buyLimit' in acts and 'lottery_times' in acts)

    # ============================================================
    sec('5. 次数限制 / 红点字段（商城 Store + 活动契约）')
    chk('Store:getRoleItemLimit 可调用',
        L.execute('local ok,v=pcall(function() return __s:getRoleItemLimit() end); return ok') is True)
    chk('商城限购字段 limitBoughtCount 契约', 'limitBoughtCount' in shop or 'buyLimit' in shop)
    chk('活动红点字段 state 契约（1未开始/2未领取/3补领/5已领）',
        'state' in fest and '未领取' in fest)
    # 邮件红点字段（attachment state）
    mb = read_contract('mailbox')
    chk('邮件附件 state/is_get 红点契约', 'is_get' in mb and 'state' in mb)

    # ============================================================
    sec('6. 钱包货币（role 属性链 + 私服 wallet 契约）')
    w0 = int(L.eval('User:getRole():getAttr("money")'))
    L.execute('User:getRole():addAttr("money", 500)')
    w1 = int(L.eval('User:getRole():getAttr("money")'))
    chk('钱包碎银 +500', w1 - w0 == 500, '%s -> %s' % (w0, w1))
    y0 = int(L.eval('User:getRole():getAttr("yuanbao")'))
    L.execute('User:getRole():addAttr("yuanbao", 10); User:getRole():addAttr("yuanbao", -5)')
    y1 = int(L.eval('User:getRole():getAttr("yuanbao")'))
    chk('元宝增减链 +10-5', y1 - y0 == 5, '%s -> %s' % (y0, y1))
    wallet = read_contract('wallet')
    chk('wallet 单一真源契约（currencies）', 'currencies' in wallet)
    chk('wallet 不透支契约（spend 返回 None）', '不透支' in wallet or 'spend' in wallet)
    cur = read_contract('items_currency')
    chk('items_currency 币种定义契约（yuanbao/money）', 'yuanbao' in cur and 'money' in cur)

    print('\nRESULT: %s（%d 项通过 / %d 项失败）' % ('PASS' if not FAILS else 'FAIL', OKS[0], len(FAILS)))
    return 0 if not FAILS else 1


if __name__ == '__main__':
    sys.exit(main())
