# -*- coding: utf-8 -*-
"""pc_client/probes/storage/run.py —— CORE-01 自检：真实存档往返 / zip 导入导出（退出码 0 通过）

流程（父进程 → 子进程，模拟"重开进程"）：
  [父] 新建 RoleHost + 最小存档 → Storage(tmp).attach()
       → 原版 User:saveRole()（trimRoleData → DataBase:setRoleData → luaTableEncode → JMForLua 加密落盘）
       → 校验角色文件存在 / 是 JHHU02 hex / 解密后是 luaTable
       → 校验 cc.UserDefault 落盘 userdefault.json
       → 导出 zip（fzjh_save_<ts>.zip）→ pickle 写 expected.pkl（全量 RoleData + 关键属性）
  [子] 全新 Python 进程（不共享任何 Lua 内存）：
       → open_runtime(saves_dir) → DataBase:getRoleData() → 与 expected 全字段深度比较
       → Role.new + Helper:tableCover + role_bootstrap.minimalInit → 属性链结果与 expected 比较
       → 另一目录 import_zip(pc 备份包) → apply_role_data → getRoleData 再比较
       → 合成一个"官服账号 v2 包"（roles/<rid>/save.json）→ import_zip 解析出 userid
  父进程核对子进程 rc=0 且输出 VERIFY PASS。

用法：
  D:/software/python/python pc_client/probes/storage/run.py
  D:/software/python/python pc_client/probes/storage/run.py --keep     # 保留临时目录
"""
from __future__ import annotations

import json
import os
import pickle
import shutil
import subprocess
import sys
import tempfile
import time
import types
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
CLIENT_DIR = os.path.dirname(os.path.dirname(HERE))   # pc_client
ROOT = os.path.dirname(CLIENT_DIR)                    # fzjh_re
if CLIENT_DIR not in sys.path:
    sys.path.insert(0, CLIENT_DIR)

ATTR_KEYS = ['atk', 'def', 'dodge', 'parry', 'effectStr', 'effectDex']


def _load_runtime(saves_dir):
    """open_runtime + 挂全局 Skill（属性链直接引用）。"""
    from core.storage import open_runtime
    L, st = open_runtime(saves_dir=saves_dir)
    g = L.globals()
    g.Skill = g.require('app.models.skill.Skill')
    return L, st, g


def _rebuild_role(L, g, role_data):
    """模拟原版 User:loadRole 的数据装载部分（Role.new → tableCover → setRole → 裁剪版 init）。"""
    from role_host import RoleHandle
    Role = g.require('app.models.role.Role')
    role = Role.new()
    g.Helper['tableCover'](g.Helper, role, role_data)
    role['id'] = 'wanjia'
    U = g.User
    U['setRole'](U, role)
    g.require('role_bootstrap').minimalInit(role)
    return RoleHandle(types.SimpleNamespace(L=L), role)


def _attrs(handle):
    out = {k: float(handle.final_attr(k)) for k in ATTR_KEYS}
    out['lv'] = float(handle.get_lv())
    out['exp'] = float(handle.get_exp())
    return out


def _make_v2_zip(path, role_id='role_probe_001', userid=23456, name='导入侠客', lv=12, exp=300):
    """构造一个官服/私服账号备份 v2 结构（save_transfer_v2.py）的最小 zip。"""
    account = {
        'accountId': 'probe', 'active': 0, 'slots_bought': 1,
        'slots': [{'index': 0, 'userid': userid, 'roleId': role_id, 'file': 'role_%s.json' % role_id}],
    }
    save = {'userid': userid, 'name': name, 'lv': lv, 'exp': exp, 'str': 20, 'dex': 15,
            'con': 15, 'int': 10, 'age': 20, 'sex': '男', 'skills': {}, 'skillPrepare': {},
            'equips': {}, 'items': {}}
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('account/account.json', json.dumps(account, ensure_ascii=False))
        z.writestr('roles/%s/save.json' % role_id, json.dumps(save, ensure_ascii=False))
        z.writestr('roles/%s/meta.json' % role_id, json.dumps({'roleId': role_id, 'userid': userid}))


# --------------------------------------------------------------------------
# 子进程：全新解释器只凭磁盘文件读档
# --------------------------------------------------------------------------
def phase_verify(saves_dir, zip_path, expected_pkl):
    from core.storage import Storage, lua_to_py, norm_json
    exp = pickle.load(open(expected_pkl, 'rb'))
    fails = []

    def chk(label, cond, detail=''):
        print('  [%s] %s%s' % ('OK' if cond else 'FAIL', label, (' — ' + detail) if detail and not cond else ''))
        if not cond:
            fails.append(label)

    # 1) 全新运行时 + 同一 saves 目录 → 原版 DataBase:getRoleData()
    L, st, g = _load_runtime(saves_dir)
    data = st.get_role_data(L)
    chk('DataBase:getRoleData() 返回 table', data is not None)
    got = norm_json(lua_to_py(data)) if data is not None else None
    chk('RoleData 全字段深度相等', got == exp['data'],
        'keys expected=%d got=%s' % (len(exp['data']), len(got) if isinstance(got, dict) else got))
    if isinstance(got, dict) and got != exp['data']:
        diff = [k for k in set(got) | set(exp['data']) if got.get(k) != exp['data'].get(k)]
        print('     差异键:', diff[:20])

    # 2) 重建 Role → 属性链结果与存档前一致
    role = _rebuild_role(L, g, data)
    attrs = _attrs(role)
    for k in ATTR_KEYS + ['lv', 'exp']:
        ok = abs(attrs[k] - exp['attrs'][k]) < 1e-9
        chk('读档属性 %-9s = %.10g' % (k, attrs[k]), ok, '期望 %.10g' % exp['attrs'][k])

    # 3) 换目录 import_zip（PC 备份包）→ apply → 再读
    d2 = tempfile.mkdtemp(prefix='fzjh_zip_import_')
    try:
        L2, st2, g2 = _load_runtime(d2)
        res = st2.import_zip(zip_path)
        chk('import_zip 识别 PC 备份包', res['format'] == 'pc_save_zip', 'got %s' % res['format'])
        chk('import_zip 解析出 RoleData', isinstance(res['role_data'], dict) and res['role_data'].get('userid') == int(exp['data'].get('userid', 0)),
            'userid=%s' % (res['role_data'] or {}).get('userid') if isinstance(res['role_data'], dict) else 'None')
        st2.apply_role_data(L2, res['role_data'])
        got2 = norm_json(lua_to_py(st2.get_role_data(L2)))
        chk('import 后读回与原始数据相等', got2 == exp['data'])
        role2 = _rebuild_role(L2, g2, st2.get_role_data(L2))
        a2 = _attrs(role2)
        chk('import 后属性一致 (atk=%.6f)' % a2['atk'], abs(a2['atk'] - exp['attrs']['atk']) < 1e-9)
    finally:
        shutil.rmtree(d2, ignore_errors=True)

    # 4) 官服账号 v2 包
    v2 = os.path.join(d2 if os.path.isdir(d2) else tempfile.gettempdir(), 'v2_probe.zip')
    try:
        _make_v2_zip(v2)
        L3, st3, g3 = _load_runtime(os.path.join(tempfile.gettempdir(), 'fzjh_v2_' + str(os.getpid())))
        res3 = st3.import_zip(v2)
        rd = res3['role_data'] or {}
        chk('import_zip 识别账号 v2 包', res3['format'] == 'account_archive_v2', 'got %s' % res3['format'])
        chk('v2 包解析 userid=23456/lv=12', rd.get('userid') == 23456 and rd.get('lv') == 12, str(rd.get('userid')))
    finally:
        try:
            os.remove(v2)
        except OSError:
            pass

    print('VERIFY %s（%d 项失败）' % ('PASS' if not fails else 'FAIL', len(fails)))
    return 0 if not fails else 1


# --------------------------------------------------------------------------
# 父进程：造档 → 落盘 → 导出 → 调子进程
# --------------------------------------------------------------------------
def phase_make(tmp_root, keep=False):
    from role_host import RoleHost
    from core.storage import Storage, lua_to_py, norm_json

    fails = []

    def chk(label, cond, detail=''):
        print('  [%s] %s%s' % ('OK' if cond else 'FAIL', label, (' — ' + detail) if detail and not cond else ''))
        if not cond:
            fails.append(label)

    saves = os.path.join(tmp_root, 'saves')
    h = RoleHost()
    role = h.create_role()
    st = Storage(saves)
    st.attach(h.L)
    g = h.L.globals()
    chk('attach 后 DataBase 为原版 app.DataBase', hasattr(g.DataBase, 'setLuaTable'))
    chk('attach 后 JMForLua/FileUtils/luaTableEncode 就位',
        g.JMForLua is not None and g.cc.FileUtils is not None and g.luaTableEncode is not None)

    # --- JMForLua 往返 + 明文透传 ---
    ct = g.JMForLua['encrypt'](g.JMForLua, '{"a":1,"s":"侠客"}')
    chk('JMForLua 加密为 JHHU02 hex（4a4848553032...）', str(ct).startswith('4a4848553032'), str(ct)[:16])
    pt = g.JMForLua['decrypt'](g.JMForLua, ct)
    chk('JMForLua 解密还原', pt == '{"a":1,"s":"侠客"}', str(pt))
    chk('JMForLua 对明文透传', g.JMForLua['decrypt'](g.JMForLua, 'not-encrypted') == 'not-encrypted')

    # --- cc.UserDefault 落盘 ---
    ud = g.cc.UserDefault
    ud['getInstance'](ud)['setStringForKey'](ud, 'probe_key', '侠客-值')
    chk('UserDefault 写入 userdefault.json', os.path.isfile(os.path.join(saves, 'userdefault.json')))
    chk('UserDefault 读回', ud['getStringForKey'](ud, 'probe_key', '') == '侠客-值')

    # --- 原版 User:saveRole() ---
    U = g.User
    U['saveRole'](U)
    rp = st.role_key_path()
    chk('角色档落盘 saves/luaTablePath/<md5(RoleData)>', os.path.isfile(rp), rp)
    raw = open(rp, encoding='utf-8').read() if os.path.isfile(rp) else ''
    chk('角色档是 hex 密文（非明文）', len(raw) > 100 and all(c in '0123456789abcdef' for c in raw.strip()))
    plain = st.jm_decrypt(raw)
    chk('解密后是 luaTable 文本', plain.startswith('{') and '__inherit' not in plain.split('=', 1)[0][:30])
    d1 = lua_to_py(st.get_role_data(h.L))
    chk('DataBase:getRoleData() 字段齐全（userid/name/lv/exp/skills）',
        isinstance(d1, dict) and d1.get('userid') == 10001 and d1.get('lv') == 50
        and d1.get('name') == '测试侠客' and isinstance(d1.get('skills'), dict),
        'keys=%s' % (len(d1) if isinstance(d1, dict) else d1))
    print('     RoleData 字段数: %d（存档前 trimRoleData 输出，含原版默认字段）' % len(d1))

    attrs = _attrs(role)
    print('     存档前属性: ' + ' '.join('%s=%.4f' % (k, attrs[k]) for k in ATTR_KEYS))

    # --- 导出 zip ---
    zip_path = os.path.join(tmp_root, 'fzjh_save_%s.zip' % time.strftime('%Y%m%d_%H%M%S'))
    zp, files = st.export_zip(zip_path)
    with zipfile.ZipFile(zp) as z:
        names = z.namelist()
    chk('export_zip 产出 manifest/RoleData.lua/userdefault.json',
        'manifest.json' in names and 'RoleData.lua' in names and 'userdefault.json' in names, str(names))
    print('     导出包: %s（%d 个条目，%d B）' % (os.path.basename(zp), len(names), os.path.getsize(zp)))

    # --- expected.pkl + 子进程验证 ---
    exp_pkl = os.path.join(tmp_root, 'expected.pkl')
    with open(exp_pkl, 'wb') as f:
        pickle.dump({'data': norm_json(d1), 'attrs': attrs}, f)
    print('\n--- 子进程（全新解释器）读档验证 ---')
    p = subprocess.run([sys.executable, os.path.abspath(__file__), '--verify', saves, zp, exp_pkl],
                       capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=300)
    print(p.stdout.rstrip())
    if p.returncode != 0 and p.stderr:
        print('[subprocess stderr]\n' + p.stderr[-1500:])
    chk('子进程验证 rc=0', p.returncode == 0, 'rc=%s' % p.returncode)

    if not keep:
        shutil.rmtree(tmp_root, ignore_errors=True)
    else:
        print('\n临时目录已保留:', tmp_root)

    print('\n== CORE-01 自检汇总 ==')
    total = len(fails) == 0
    print('RESULT:', 'PASS' if total else 'FAIL（%s）' % ', '.join(fails))
    return 0 if total else 1


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    except Exception:
        pass
    if '--verify' in argv:
        i = argv.index('--verify')
        return phase_verify(argv[i + 1], argv[i + 2], argv[i + 3])
    want_keep = '--keep' in argv
    if '--keep' in argv:
        argv.remove('--keep')
    root = tempfile.mkdtemp(prefix='fzjh_storage_probe_')
    print('CORE-01 存储层自检　root =', root)
    print('--- 父进程：存档 → 落盘 → 导出 ---')
    return phase_make(root, keep=want_keep)


if __name__ == '__main__':
    sys.exit(main())
