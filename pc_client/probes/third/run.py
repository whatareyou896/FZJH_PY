# -*- coding: utf-8 -*-
"""CORE-03 自检：third.* 层。

用法（必须在 fzjh_re 下）：
    D:/software/python/python pc_client/probes/third/run.py

验收三部分：
  1) json.encode/decode 与 Python json 对拍 20 例（解码->再编码->Python 比较）
  2) rx 建流 + tick 派发（Subject 直通 + CooperativeScheduler 经 _PC_BUS.step 延迟投递）
  3) third.class / third.inherit 行为 3 例（cocos class、inherit 克隆语义、NewClass）
"""
from __future__ import annotations

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CLIENT = os.path.dirname(os.path.dirname(HERE))
ROOT = os.path.dirname(CLIENT)
sys.path.insert(0, CLIENT)

from core.loader import create_runtime  # noqa: E402

JSON_CASES = [
    0, 1, -1, 3.14, 1e10, 2.5e-3,
    "", "abc", "a\"b\\c", "中文/值", "line\nbreak", "tab\tcr\rbs\bff\f",
    True, False,
    [], [1, 2, 3], [[1], [2, 3]], ["a", 1, True],
    {"flag": True, "num": 0}, {"a": 1}, {"a": {"b": [1, 2]}}, {"中文": "值", "n": -7},
]
# 注：原版 rxi json 的 encode_table 把空表一律写成 []（decode("{}") 后再 encode 得 "[]"），
# 属于上游既有退化；对拍样本不含空对象，避免把原版行为误判为 shim 缺陷。


def main() -> int:
    L = create_runtime()
    g = L.globals()
    failures = []

    # ---- 准备 Lua 侧工具 ----
    L.execute('''
        __J = require("third.json.json")
        function __json_rt(s) return __J.encode(__J.decode(s)) end
    ''')

    # ---- 1. json 对拍 20 例 ----
    passed = 0
    for i, obj in enumerate(JSON_CASES[:20], 1):
        py_text = json.dumps(obj, ensure_ascii=False, separators=(',', ':'))
        g.__in = py_text
        L.execute('__out = __json_rt(__in)')
        lua_text = str(g.__out)
        try:
            back = json.loads(lua_text)
        except Exception as exc:
            back = 'INVALID JSON: %r (%s)' % (lua_text, exc)
        if back == obj:
            passed += 1
        else:
            failures.append('json#%d: py=%r lua=%r back=%r' % (i, py_text, lua_text, back))
    print('json 对拍: %d/20' % passed)

    # ---- 2. rx 建流 + tick 派发 ----
    L.execute('''
        __rx_values = {}
        __rx_sub = third.rx.Subject.create()
        __rx_sub:subscribe(function(v) table.insert(__rx_values, v) end)
        __rx_sub:onNext(7)
        __rx_sub:onNext(8)
        third.rx.Observable.of(42)
            :delay(0.1, third.rx.scheduler)
            :subscribe(function(v) table.insert(__rx_values, v) end)
    ''')
    before = int(L.eval('#__rx_values'))
    L.execute('_PC_BUS.step(0.06)')
    L.execute('_PC_BUS.step(0.06)')
    after = int(L.eval('#__rx_values'))
    values = [L.eval('__rx_values[%d]' % i) for i in range(1, after + 1)]
    if before != 2:
        failures.append('rx Subject 直通失败: before=%r' % before)
    if after != 3 or values[-1] != 42:
        failures.append('rx tick 派发失败: after=%r values=%r' % (after, values))
    print('rx 直通=%d tick派发=%s values=%r' % (before, after == 3 and values[-1] == 42, values))

    # ---- 3. class / inherit 3 例 ----
    L.execute('''
        __tri = {}
        local function add(name, ok, info)
            table.insert(__tri, { name = name, ok = ok == true, info = tostring(info or "") })
        end

        local ok1, e1 = pcall(function()
            local Base = class("Base")
            function Base:foo() return 1 end
            local Child = class("Child", Base)
            function Child:bar() return self:foo() + 1 end
            local c = Child.new()
            assert(c:bar() == 2, "bar")
            assert(iskindof(Child, "Base") == true, "iskindof")
        end)
        add("cocos class + iskindof", ok1, e1)

        local ok2, e2 = pcall(function()
            local parent = { x = 1, t = { a = 1 } }
            local child = third.inherit({ y = 2 }, parent)
            assert(child.x == 1, "parent field")
            assert(child.t.a == 1, "nested parent field")
            child.t.a = 9
            assert(parent.t.a == 1, "clone-on-read")
            local n = 0
            for k, v in pairs(child) do n = n + 1 end
            assert(n == 3, "pairs count=" .. tostring(n))
        end)
        add("third.inherit", ok2, e2)

        local ok3, e3 = pcall(function()
            local C = third.NewClass("C", {}, {
                foo = function(self) return self.v or 7 end,
            })
            local c = C.new()
            assert(c:foo() == 7, "NewClass method")
            local d = C.new({ v = 11 })
            assert(d:foo() == 11, "NewClass ctor data")
        end)
        add("third.NewClass", ok3, e3)
    ''')
    tri_count = int(L.eval('#__tri'))
    for i in range(1, tri_count + 1):
        name = str(L.eval('__tri[%d].name' % i))
        ok = bool(L.eval('__tri[%d].ok' % i))
        info = str(L.eval('__tri[%d].info' % i))
        print('%-28s %s %s' % (name, 'PASS' if ok else 'FAIL', info if not ok else ''))
        if not ok:
            failures.append('tri#' + name + ': ' + info)
    if tri_count != 3:
        failures.append('tri 例数=%d，期望 3' % tri_count)

    # ---- 汇总 ----
    if failures:
        print('FAILURES:')
        for line in failures:
            print('  ' + line)
        print('RESULT: FAIL')
        return 1
    print('RESULT: PASS')
    return 0


if __name__ == '__main__':
    sys.exit(main())
