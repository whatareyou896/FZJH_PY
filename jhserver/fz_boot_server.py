# -*- coding: utf-8 -*-
# ================= 离线包路径根（fz_make_offline_bundle.py 自动注入） =================
# 手机上整个服务端就是一个目录，表在哪、状态写哪，全部相对包根算。
# （有的模块原来把绝对路径写死，本身没 import os —— 这里一并补上）
import os
import os as _osp


def _off_find_bundle(_f):
    """从模块所在目录往上找包根（认 fz_boot_server.py）。
    ★ fz_api/*.py 的 __file__ 在 <根>/fz_api/ 下，直接 dirname 会算错一层。"""
    _d = _osp.path.dirname(_osp.path.abspath(_f))
    for _ in range(6):
        if _osp.path.exists(_osp.path.join(_d, 'fz_boot_server.py')):
            return _d
        _u = _osp.path.dirname(_d)
        if _u == _d:
            break
        _d = _u
    return _osp.path.dirname(_osp.path.abspath(_f))


_OFF_BUNDLE = _off_find_bundle(__file__)
_OFF_FZ_ROOT = _osp.path.join(_OFF_BUNDLE, 'client_fz')
_OFF_INK_ROOT = _osp.path.join(_OFF_BUNDLE, 'client_ink')
_OFF_WORK_ROOT = _OFF_BUNDLE
# =====================================================================================
# ★ 2026-10-04 商城空货架修复：客户端资源表解析——PC 开发树优先，设备上自动回退
#   到包内 client_fz 副本（jhserver/client_fz = fangzhi_lua_dec 的同步拷贝）。
def _fz_res(*parts):
    base = os.path.join(_OFF_FZ_ROOT, 'res', 'script')
    if not os.path.isdir(base):
        base = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            'client_fz', 'res', 'script')
    return os.path.join(base, *parts)

# -*- coding: utf-8 -*-
"""
fz_boot_server.py —— 她客户端启动链的**我们自己的服务端**（L1-b）

她客户端启动时要走这些接口（实测，见 `武动仙途/L1_入口清单_她客户端启动链.md`）：

    POST /api/service/exchange_publickey      ← JHHU02：服务器下发**会话密钥表**
         /v1/checkUpdate                     ← JHHU02
         /v1/getMd5List                      ← JHHU02（2.29MB，md5 清单闸门）
    GET  /api/v5/get_time                    ← FZJH03
         /api/v5/getWebConfig                ← FZJH03
         /api/v5/get_token                   ← FZJH03
         /api/v5/get_partition_list2         ← FZJH03
    POST /api/v5/report_cheat                ← FZJH03

App 侧 `FzLocalServer.rewrite()` 把它们改写到 `http://127.0.0.1:7900`
（设备侧由 `adb reverse tcp:7900 tcp:7900` 接到本进程）。

★ 关键机制（这一轮实测才搞明白，之前"FZJH03 解不出来"是误判）
    * JHHU02 的 key/iv 我们早就掌握（固定）；
    * **FZJH03 的 key 是每会话一把**，由服务器在第一个接口 `exchange_publickey` 的响应里下发：
          {"errcode":0,"data":"[{\"k\":\"...\",\"h\":\"FZJH02\"},
                               {\"k\":\"<32位>\",\"h\":\"FZJH03\",\"i\":\"PcIQIZifRalhZ88n\"},
                               {\"k\":\"...\",\"h\":\"FXXF03\"}]"}
      （实测两局：52100396… 与 06e1e3f8… 不一样）
    * 所以"我们自己的服务端"必须：**自己发一把 FZJH03 key**，再用它加密后面所有 /api/v5/* 响应。
      ——之前直接把官方那把 key 拿来用，客户端会解出乱码、JSON 解析失败、进程 abort。

行为
----
* 认识的接口 -> 我们自己应答（明文来自 `boot_templates/*.json`，我们自己的值现算）；
* 不认识的接口 -> 原样转发官方，并把**请求/响应带标签**落盘到
  `boot_capture/session_<时间>/`（每个会话一个目录，配它自己的 exchange_publickey.bin，
   以后任何时候都能拿该会话的 key 解出来）；
* `boot_answers/<接口名>.bin` 存在时优先回它（原始字节，用来做单点实验）。

用法：
    python fz_boot_server.py --port 7900            # 我们应答 + 其余转发 + 全程落盘
    python fz_boot_server.py --port 7900 --relay-only   # 只当记录代理（全部转发官方）
    python fz_boot_server.py --port 7900 --no-relay     # 不转发，没实现的一律 404
"""

import argparse
import binascii
import contextlib
import hashlib
import http.client
import http.server
import json
import os
import random
import re
import shutil
import ssl
import sys
import tempfile
import threading
import time
import urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
# 发布包调试面（状态页/明文探针/MUD 钱庄桥）默认关闭；排障时 FZ_DEV_TOOLS=1。
_DEV_TOOLS = os.environ.get('FZ_DEV_TOOLS') == '1'
sys.path.insert(0, HERE)

import importlib.util

_spec = importlib.util.spec_from_file_location('fzc', os.path.join(HERE, 'fz_crypto.py'))
fzc = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(fzc)
ASSET_MAGIC = fzc.ASSET_MAGIC

CAPTURE_DIR = os.path.join(HERE, 'boot_capture')
ANSWERS_DIR = os.path.join(HERE, 'boot_answers')
TEMPLATE_DIR = os.path.join(HERE, 'boot_templates')
LOG_PATH = os.path.join(HERE, 'boot_log.txt')

API_HOST = 'android.fzjh.xiaohoutiaotiao.com'
UPDATE_HOST = 'update.xiaohoutiaotiao.com'
HOP_HEADERS = {
    'host', 'content-length', 'connection', 'keep-alive', 'transfer-encoding',
    'accept-encoding', 'proxy-connection', 'te', 'trailer', 'upgrade',
}

# ★★ 出站**身份头**：任何转发到官方 / 抓包的请求都必须剥掉。
#   2026-10-21 审计发现：`device` 头里嵌着 `dev_idfv`，其值**就是客户端 uuid**
#   （见 `official_get_game_config.meta.json`）—— 只剥 uuid/userid 是不够的，
#   设备身份仍然会随每一次转发外泄，违反「身份别名不出私服」。
#   `capture_forward` 与 L2 relay 原来只排除了 HOP_HEADERS，这里统一补上。
OUTBOUND_IDENTITY_HEADERS = {
    'uuid', 'userid', 'accountid', 'account_id',
    'device', 'dev_idfv', 'devidfv', 'oaid', 'imei', 'idfa', 'android_id',
    'authorization', 'cookie', 'set-cookie', 'token',
}

_port = 7900

# ★★★ 对外零外发（2026-09-29 事故后改成默认关）★★★
#   事故：这两个开关以前默认开，于是**我们没实现的接口会被原样转发到官方服务器**，
#   而转发时带着客户端的原始头（pkname=com.zzxxa.mud / userid=9048719784 /
#   uuid=guanfang62c827d2fbb9bc04b8ad4e10）——等于用私服客户端去写老板的官方账号。
#   实测写进去过：upload_user_file_3/kaishi/3（存档上传）、update_unlock_record（解锁记录）、
#   report_cheat（客户端反外挂自报）、create_account。官方因此报「角色数据异常」。
#   ⇒ 现在：默认不转发；要转发必须显式 `--relay`；**即使 `--relay`，写方法（非 GET）也一律不转发**，
#     除非再显式加 `--relay-writes`（双开关，正常开发永远不该打开）。
_relay = False
_relay_writes = False
_relay_only = False
_permissive = True       # 未实现的 /api/v5/* 回 errcode=0（探索用，--strict 关掉）

# 见文件末尾"宽容应答"那段：动作类未实现接口一律回 errcode=1，避免静默卡死。
# 清单由 `work/tmp_gapaudit.py --emit` 生成。
_PERMISSIVE_ACTIONS = set()
try:
    with open(os.path.join(HERE, 'permissive_gap.json'), encoding='utf-8') as _f:
        _PERMISSIVE_ACTIONS = set(json.load(_f).get('action') or [])
except Exception:                           # noqa: BLE001
    pass
SESSION = {'dir': None, 'key': None, 'ts': 0, 'token': ''}

# ★★ 她客户端对**除下面四个之外**的所有接口都要校验响应签名（`app/extends/Http.lua:117-156`）：
#      响应头必须带 time / nonce / signature，
#      signature == md5( time & "&" & nonce & "&" & 响应体 & "&" & T_TOKEN )
#    缺头 -> 客户端自己合成 {"errcode":1002}；签名不符 -> {"errcode":1003}。
#    T_TOKEN 就是 `get_token` 里发的那个 token —— 我们自己发的，所以签名我们算得出来。
SIG_EXEMPT = ('get_time', 'get_token', 'report_cheat', 'getWebConfig')




def log(msg):
    line = '[boot] ' + msg
    try:
        print(line, flush=True)
    except UnicodeEncodeError:
        print(line.encode('utf-8', 'replace').decode('ascii', 'replace'), flush=True)


def name_of(path):
    return path.strip('/').replace('/', '_').replace('?', '_') or 'root'


def append_log(block):
    try:
        with open(LOG_PATH, 'a', encoding='utf-8') as f:
            f.write(block + '\n')
    except OSError as e:
        log('写日志失败 %s' % e)


def hex_or_empty(b, limit=4000):
    if not b:
        return ''
    return b[:limit].hex() + ('...(共 %d 字节)' % len(b) if len(b) > limit else '')


# -----------------------------------------------------------------------------
# 状态页（给老板看的，不开 Termux 也能查）
#   浏览器打开 http://127.0.0.1:7900/status 就行 —— 明文 HTML，不需要签名头。
#   手机上是同一个地址（私服在手机自己身上）。
# -----------------------------------------------------------------------------
BOOT_TS = time.time()
REQ_RING = []                      # 不用 collections.deque，省一个 import
RING_MAX = 40


def _ring_add(item):
    REQ_RING.append(item)
    while len(REQ_RING) > RING_MAX:
        del REQ_RING[0]


def _esc(s):
    return (str(s).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;'))


def _hm(ts):
    return time.strftime('%H:%M:%S', time.localtime(ts))


def status_page():
    up = time.time() - BOOT_TS
    h, m = int(up // 3600), int((up % 3600) // 60)
    try:
        with open(LOG_PATH, 'r', encoding='utf-8', errors='replace') as f:
            tail = f.read()[-8000:].split('\n')[-40:]
    except OSError:
        tail = ['(还没有日志)']
    rows = ''.join(
        '<tr><td>%s</td><td>%s</td><td>%s %s</td></tr>' % r for r in REQ_RING[::-1])
    tailtxt = _esc('\n'.join(tail))
    role_info = ''
    try:
        p = os.path.join(ROLE_DIR, 'full.json')
        if os.path.exists(p):
            with open(p, 'r', encoding='utf-8') as f:
                r = json.load(f)
            role_info = ('lv=%s  %s  金钱=%s  先天 臂力%s/悟性%s/根骨%s/身法%s  福缘=%s'
                         % (r.get('lv'), r.get('name'), r.get('money'),
                            r.get('str'), r.get('int'), r.get('con'), r.get('dex'), r.get('luck')))
    except Exception as e:                             # noqa: BLE001
        role_info = '（读角色档失败 %s）' % e
    n_saves = len([n for n in os.listdir(SAVE_DIR)]) if os.path.isdir(SAVE_DIR) else 0
    n_tpl = len([n for n in os.listdir(TEMPLATE_DIR)]) if os.path.isdir(TEMPLATE_DIR) else 0
    return '''<!doctype html><html lang="zh"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>我叫江湖 · 私服状态</title>
<style>body{font-family:sans-serif;margin:16px;background:#111;color:#e8e8e8}
h1{font-size:20px} .ok{color:#6f6}.bad{color:#f66} table{border-collapse:collapse;width:100%%;font-size:13px}
td,th{border-bottom:1px solid #333;padding:4px 6px;text-align:left}
pre{background:#000;padding:10px;overflow:auto;font-size:12px;line-height:1.5}
.k{color:#8cf}</style></head><body>
<h1>我叫江湖 · 本地私服状态</h1>
<p><b class="ok">● 正在运行</b>　已运行 %d 小时 %d 分（启动于 %s）<br>
端口 <span class="k">%d</span>　对外转发 relay=%s　写请求转发 relay_writes=%s　角色来源 role=%s<br>
客户端应该连：<span class="k">http://127.0.0.1:%d</span></p>
<p>角色档：%s<br>存档文件 %d 个　模板 %d 个</p>
<h3>最近请求（新→旧）</h3>
<table><tr><th>时间</th><th>来源</th><th>请求</th></tr>%s</table>
<h3>服务端日志（最后 40 行）</h3><pre>%s</pre>
<p style="color:#888;font-size:12px">刷新页面就能看最新状态；手机浏览器把这一页加到桌面更方便。
日志文件也在私服目录里：boot_log.txt</p>
</body></html>''' % (h, m, _hm(BOOT_TS), _port, _relay, _relay_writes, ROLE_MODE, _port,
                     role_info, n_saves, n_tpl, rows, tailtxt)


def load_template(name, default=None):
    p = os.path.join(TEMPLATE_DIR, name + '.json')
    try:
        with open(p, 'r', encoding='utf-8') as f:
            return json.load(f)
    except OSError:
        return default


def enc_jhhu02(obj):
    return fzc.encrypt(json.dumps(obj, ensure_ascii=False, separators=(',', ':')).encode('utf-8'), ASSET_MAGIC)


def enc_session(obj):
    """用持久化的 FZJH03 密钥加密业务响应。"""
    key = ensure_session_key()
    plain = json.dumps(obj, ensure_ascii=False, separators=(',', ':')).encode('utf-8')
    return fzc.encrypt_with(plain, b'FZJH03', key, fzc.KNOWN[b'FZJH03']['iv'])


def new_session():
    d = os.path.join(CAPTURE_DIR, 'session_' + time.strftime('%H%M%S'))
    os.makedirs(d, exist_ok=True)
    SESSION['dir'] = d
    SESSION['ts'] = time.time()
    return d


# 服务进程可能并发启动；锁住读取、生成和原子发布整个过程。
SESSION_KEY_FILE = os.path.join(HERE, 'session_key.txt')
SESSION_KEY_LOCK_FILE = SESSION_KEY_FILE + '.lock'
_session_key_lock = threading.Lock()


@contextlib.contextmanager
def _session_key_file_lock():
    """跨进程锁。

    ★ Windows 下两个进程同时首次打开空的锁文件时，都会补写 `\\0` 再 flush；
      后到的一方可能拿到 `PermissionError: [Errno 13]`（实测并发启动约 40% 撞上，
      进程直接退出）。这里只对「打开/补零/取锁」重试，业务异常仍原样抛出。
    """
    last_err = None
    for _ in range(50):
        lock_file = None
        try:
            lock_file = open(SESSION_KEY_LOCK_FILE, 'a+b')
            if os.name == 'nt':
                import msvcrt
                lock_file.seek(0, os.SEEK_END)
                if lock_file.tell() == 0:
                    lock_file.write(b'\0')
                    lock_file.flush()
                lock_file.seek(0)
                msvcrt.locking(lock_file.fileno(), msvcrt.LK_LOCK, 1)
            else:
                import fcntl
                fcntl.flock(lock_file.fileno(), fcntl.LOCK_EX)
        except OSError as e:
            last_err = e
            if lock_file is not None:
                try:
                    lock_file.close()
                except OSError:
                    pass
            time.sleep(0.05)
            continue
        try:
            yield
        finally:
            try:
                if os.name == 'nt':
                    import msvcrt
                    lock_file.seek(0)
                    msvcrt.locking(lock_file.fileno(), msvcrt.LK_UNLCK, 1)
                else:
                    import fcntl
                    fcntl.flock(lock_file.fileno(), fcntl.LOCK_UN)
            finally:
                lock_file.close()
        return
    raise last_err or OSError('could not acquire session key lock')


def load_session_key():
    try:
        with open(SESSION_KEY_FILE, 'rb') as f:
            key = f.read().strip()
    except FileNotFoundError:
        return None
    return key if len(key) == 32 and all(32 <= c < 127 for c in key) else None


def ensure_session_key():
    with _session_key_lock:
        if SESSION['key'] is not None:
            return SESSION['key']
        with _session_key_file_lock():
            key = load_session_key()
            if key is None:
                key = binascii.hexlify(os.urandom(16))
                temp_path = None
                try:
                    with tempfile.NamedTemporaryFile(dir=HERE, prefix='.session_key_', delete=False) as f:
                        temp_path = f.name
                        f.write(key)
                        f.flush()
                        os.fsync(f.fileno())
                    os.replace(temp_path, SESSION_KEY_FILE)
                finally:
                    if temp_path is not None and os.path.exists(temp_path):
                        os.unlink(temp_path)
                log('已持久化新的会话密钥；客户端需通过握手同步')
            else:
                log('续用已保存的会话密钥')
            SESSION['key'] = key
            fzc.KNOWN[b'FZJH03'] = {'key': key, 'iv': fzc.KNOWN[b'FZJH03']['iv']}
            return key


# 同理：`T_TOKEN` 是客户端**启动时**从 get_token 拿一次就存住的；
# 我们重启后 token 变了的话，签名头就对不上（现在客户端已跳过签名校验，
# 但保持 token 不变更贴近"她的真实服务端"行为，也便于排查）。
SESSION_TOKEN_FILE = os.path.join(HERE, 'session_token.txt')

# 排行榜"尊姓大名"是否已登记过（登记过就不再逼你改名）
NAME_CHANGED_FILE = os.path.join(HERE, 'name_changed.txt')


def save_session_token(tok):
    try:
        with open(SESSION_TOKEN_FILE, 'w', encoding='ascii') as f:
            f.write(tok)
    except OSError as e:
        log('token 落盘失败 %s' % e)


def load_session_token():
    try:
        with open(SESSION_TOKEN_FILE, 'r', encoding='ascii') as f:
            return f.read().strip()
    except OSError:
        return ''


# ---------------------------------------------------------------------------
# 我们自己的应答（返回 bytes；返回 None = 不接管，交给转发/404）
# ---------------------------------------------------------------------------
def answer_exchange_publickey():
    """重复握手始终发放同一把持久化密钥。"""
    key = ensure_session_key().decode('ascii')
    table = [
        {'k': 'eb42cb65f5a811030770ca7e4a5b7e6f', 'h': 'FZJH02'},
        {'k': key, 'h': 'FZJH03', 'i': 'PcIQIZifRalhZ88n'},
        {'k': 'eb42cb65f5a811030770ca7e4a5b7e6f', 'h': 'FXXF03'},
    ]
    # ensure_session_key 同时登记解密所用的密钥。
    return enc_jhhu02({'errcode': 0, 'data': json.dumps(table, ensure_ascii=False)})


# ==========================================================================
# ★ M1 · 引导配置接管（官方客户端启动链的**第一步**）
# --------------------------------------------------------------------------
# 官方客户端 initConfig() 的流程（反编译 @0x63e94c，逐条确认）：
#     RequestTool::HttpGet("https://android.fzjh.xiaohoutiaotiao.com/api/service/get_game_config")
#       → JM::stringDecrypt(...)            ← 应答是 JM 容器（固定密钥 JHHU02）
#       → rapidjson 解析 → GameConfig::parserConfig()  @0x63cfbc
# 应答结构由 parserConfig 反编译确定（见 docs/10 §1.2.1）：
#     serverList / updateList / socketList：**非空数组**，元素为对象，含字符串成员 "host"
#     notice：对象，含 type / msg
# 三类 host 分别落到 GameConfig::serverHost(i) / updateHost(i) / socketHost(i)，
# 即客户端的业务 API、更新通道、长连接 —— **改这一个接口就等于接管全部后端**。
# ==========================================================================
BACKEND_HOST = os.environ.get('FZ_BACKEND_HOST', 'http://127.0.0.1:7901/')
# socketList 的 host 在官方样本里是「host:port」形式（无 scheme）：119.23.215.99:9529
SOCKET_HOST = os.environ.get('FZ_SOCKET_HOST', '127.0.0.1:7901')
# 控制 get_game_config 的应答形态。
#   official = **默认（正常形态）**：`{errcode:0, data:"<渠道分键的 JSON 字符串>"}`
#   hex      = 诊断用：只有顶层 serverList/updateList/socketList（**客户端解析不到**，
#              `initConfig` 会静默重试 5 次后报「初始化失败，检查网络情况」）
#   raw / plain / e3 / minimal = 诊断用，见下方分支
#
# ★ 2026-10-21：默认值曾经是 `hex`，于是**不带环境变量重启**就会把客户端打挂
#   （实测：`fz_boot_server.py --port 7901 --no-relay` 起来后进游戏即报初始化失败，
#   日志里是连续的 `get_game_config[hex]`）。默认值改成 `official`。
GC_MODE = os.environ.get('FZ_GC_MODE', 'official')


OFFICIAL_GC_URL = 'https://android.fzjh.xiaohoutiaotiao.com/api/service/get_game_config'
_GC_RELAY_DONE = [False]


def relay_official_gc(headers):
    """★ 受权一次性抓取（2026-10-20，用户明确授权）：

    把客户端发来的引导请求**原样转发**给官方接口，把原始应答逐字节落盘后原样回给客户端。
    目的：拿到官方引导应答的**真实格式**（容器/密钥/JSON 结构），这是唯一可靠的解法 ——
    我们已用四种应答形态做过对照实验，全部被客户端拒绝（见 docs/10 §9.2）。
    只抓一次（_GC_RELAY_DONE 守卫），避免对线上服务造成重复请求。
    """
    import urllib.request
    if _GC_RELAY_DONE[0]:
        log('!! 官方引导应答已抓过，本次不再外发；回落到本地应答')
        return None
    # ★ 不再带 `device`：它嵌着 `dev_idfv` = 客户端 uuid（身份别名不外泄）
    keep = ('ver', 'platform', 'channel', 'accept', 'content-type', 'user-agent')
    hdrs = {k: v for k, v in (headers or {}).items() if k.lower() in keep}
    log('★★ 受权抓取：转发引导请求 → %s' % OFFICIAL_GC_URL)
    log('   转发头：%s' % json.dumps(hdrs, ensure_ascii=False)[:400])
    try:
        req = urllib.request.Request(OFFICIAL_GC_URL, headers=hdrs)
        with urllib.request.urlopen(req, timeout=20) as r:
            raw = r.read()
            status = getattr(r, 'status', 200)
            resp_hdrs = dict(r.headers)
    except Exception as e:                                    # noqa: BLE001
        log('!! 抓取失败：%r' % (e,))
        return None
    _GC_RELAY_DONE[0] = True
    dump = os.path.join(HERE, 'official_get_game_config.bin')
    with open(dump, 'wb') as f:
        f.write(raw)
    meta = {
        'url': OFFICIAL_GC_URL, 'status': status, 'req_headers': hdrs,
        'resp_headers': resp_hdrs, 'body_len': len(raw),
        'body_head': raw[:400].decode('latin1', 'replace'),
    }
    with open(os.path.join(HERE, 'official_get_game_config.meta.json'), 'w', encoding='utf-8') as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)
    log('★★ 官方应答已落盘：%s（%d 字节，HTTP %s）' % (dump, len(raw), status))
    log('   应答头：%s' % json.dumps(resp_hdrs, ensure_ascii=False)[:300])
    log('   应答体前 120 字节：%r' % raw[:120])
    return raw


_GC_RW_CACHE = {'ts': 0.0, 'raw': None}


def relay_official_gc_rewrite(headers):
    """L2 relay 专用：取官方引导配置，但把**三类 host 全部改回本机**。

    为什么不能直接用 `relay_official_gc` 的原样应答：
      `get_game_config` 下发的 `serverList`/`updateList` 是**官方主机**，
      客户端拿到后就会**绕过我们直连官方**，后续业务流量一个字节都抓不到。
      ⇒ 必须解容器 → 改 host → 重新加密，客户端才会把所有请求继续发给我们。

    结构（实测）：容器 JHHU02，明文 `{errcode:0, data:"<json 字符串>"}`，
    那个字符串里 `_common` 与各渠道段（`huawei` …）都各有一份 host 列表。

    缓存 60 秒：一条会话里客户端可能多次取引导，别每次都打官方。
    """
    import time as _t
    import urllib.request
    if _GC_RW_CACHE['raw'] and (_t.time() - _GC_RW_CACHE['ts']) < 60:
        return _GC_RW_CACHE['raw']

    # ★ 剥掉 `device`/`uuid`/`userid`：`device.dev_idfv` 就是客户端 uuid，
    #   带上去等于把私服身份别名发给官方。
    keep = ('ver', 'platform', 'channel',
            'accept', 'content-type', 'user-agent')
    hdrs = {k: v for k, v in (headers or {}).items() if k.lower() in keep}
    try:
        req = urllib.request.Request(OFFICIAL_GC_URL, headers=hdrs)
        with urllib.request.urlopen(req, timeout=20) as r:
            raw = r.read()
    except Exception as e:                                    # noqa: BLE001
        log('!! [L2] 取官方引导失败：%r；回落到本地应答' % (e,))
        return None

    try:
        plain = fzc.decrypt(raw)
        obj = json.loads(plain[0] if isinstance(plain, tuple) else plain)
        data = obj.get('data')
        if isinstance(data, str):
            data = json.loads(data)
        n = 0
        for section in data.values():                         # _common + 各渠道段
            if not isinstance(section, dict):
                continue
            for key in ('serverList', 'updateList', 'socketList'):
                v = section.get(key)
                if isinstance(v, list) and v:
                    section[key] = [{'host': BACKEND_HOST}]
                    n += 1
                elif isinstance(v, dict):
                    section[key] = {'host': BACKEND_HOST}
                    n += 1
        if not n:
            log('!! [L2] 官方引导里没找到 host 字段，结构与预期不符')
        obj['data'] = json.dumps(data, ensure_ascii=False)
        out = fzc.encrypt(json.dumps(obj, ensure_ascii=False,
                                     separators=(',', ':')).encode('utf-8'), b'JHHU02')
        _GC_RW_CACHE.update({'ts': _t.time(), 'raw': out})
        log('★★ [L2] 官方引导已改写 host → %s（改 %d 处，%d 字节）'
            % (BACKEND_HOST, n, len(out)))
        return out
    except Exception as e:                                    # noqa: BLE001
        log('!! [L2] 改写官方引导失败：%r' % (e,))
        return None


# ==========================================================================
# ★ 受权抓包（2026-10-20，用户明确授权）
# --------------------------------------------------------------------------
# 原则：**所有不确定的契约都抓官方 API 来确定，不靠猜。**
# 打开 FZ_CAPTURE_ALL=1 后，凡是我们本地没接管的接口，一律原样转发给官方对应主机，
# 并把「请求头 + 请求体 + 响应头 + 响应体」逐字节落盘到 analysis/m1/capture/，
# 再把官方应答原样回给客户端。
# 官方主机分工（fz_boot_server.official_host）：/v1/* → update 主机；其余 → api 主机。
# ==========================================================================
CAPTURE_DIR = os.path.join(HERE, '..', 'capture')
_CAP_SEQ = [0]
CAPTURE_ALL = os.environ.get('FZ_CAPTURE_ALL', '') == '1'
CAPTURE_POST = os.environ.get('FZ_CAPTURE_POST', '') == '1'
#: ★ L2 relay 抓包模式（docs/11 §4.2， 用户 2026-10-21 选择「自己在模拟器登录」）。
#:  打开后：
#:   · 引导走 `FZ_GC_MODE=relay-rewrite`（官方内容 + host 改回本机）
#:   · **登录链路**与**只读接口**原样转发官方并落盘（`is_l2_forwardable`）
#:   · 其余一律本地 404 —— 绝不替用户对官方做写操作
L2_MODE = os.environ.get('FZ_L2_MODE', '') == '1'
#: ★★ 是否允许把 `create_account` 转发官方（**默认关闭**）。
#:
#: 为什么单独一个开关：这个游戏**没有账号密码登录** —— 客户端启动流程就是
#: `StartGameLayer.lua:42/76/123` 发 `create_account`（`userid=-1` 建号 / `-3` 带档）。
#: 也就是说，"在官方登录"在这款游戏里等价于"用本机 uuid 在建号"。
#: 转发它 = **在官方服务器上为这个 uuid 创建一个真实账号**（不可撤销）。
#: 所以要显式打开，且只在你确认可以时才开：
#:
#:     FZ_L2_ALLOW_CREATE=1  FZ_L2_MODE=1  FZ_CAPTURE_ALL=1  FZ_GC_MODE=relay-rewrite
L2_ALLOW_CREATE = os.environ.get('FZ_L2_ALLOW_CREATE', '') == '1'

# ★ 只读语义白名单：这些词出现在接口名里 ⇒ 即使方法是 POST 也认为「只读」，可安全转发官方。
#   反之 create_/buy_/upload_/save_/del_/set_/update_ 等一律仍被安全闸门拦住 ——
#   官方服务器上那个账号是真实账号，写操作等于替它对官方做事，不能因为抓包就放开。
_READONLY_HINTS = ('get', 'view', 'query', 'check', 'list', 'info', 'md5', 'time',
                   'token', 'partition', 'rank', 'board', 'sign', 'search', 'count')


def is_readonly_endpoint(path):
    name = path.rsplit('/', 1)[-1].lower()
    if not name:
        return False
    if name.startswith(('create', 'buy', 'upload', 'save', 'del', 'set', 'update',
                        'add', 'remove', 'reset', 'do_', 'make', 'use', 'send', 'bind')):
        return False
    return any(h in name for h in _READONLY_HINTS)


#: ★ L2 relay 抓包（docs/11 §4.2）—— **只放行"建立会话"所必需的非只读接口**。
#:   多一个都不行：这些请求会带着用户的**真实官方账号**打到官方服务器上。
#:   任何会改角色数据的接口（create_account / buy_* / use_* / claim_* / save_* …）
#:   一律不在表内，继续走本地 404。
L2_LOGIN_ENDPOINTS = frozenset({
    'login', 'login_device', 'login_device_2',
    'send_verify_code', 'verify_code', 'get_uuid',
    # ★★ 握手与时间**必须也走官方**：
    #    `exchange_publickey` 下发的是**会话密钥**，客户端之后用它解密所有应答。
    #    如果本地回我们自己的钥、却把业务请求转发给官方，官方会用**官方那把钥**
    #    加密回复 ⇒ 客户端解不开 ⇒ 满屏乱码/网络错误。
    #    这是 L2 能否成立的关键一环，不是可选项。
    'exchange_publickey', 'get_time',
})


def is_l2_forwardable(path):
    name = path.rsplit('/', 1)[-1].lower()
    if name in L2_LOGIN_ENDPOINTS:
        return True
    # 建号：只有显式 `FZ_L2_ALLOW_CREATE=1` 才放行（会在官方创建真实账号）
    if name == 'create_account' and L2_ALLOW_CREATE:
        return True
    return is_readonly_endpoint(path)


def capture_forward(method, path, headers, body):
    """把请求原样转发给官方主机，落盘原始请求/应答，返回官方原始应答字节。"""
    import http.client
    import urllib.parse
    host, is_api = official_host(path)
    scheme = 'https' if is_api else 'http'
    conn_cls = http.client.HTTPSConnection if is_api else http.client.HTTPConnection
    fwd_headers = {k: v for k, v in (headers or {}).items()
                   if k.lower() not in ('host', 'connection', 'content-length', 'accept-encoding')
                   and k.lower() not in OUTBOUND_IDENTITY_HEADERS}
    fwd_headers['Host'] = host
    try:
        conn = conn_cls(host, timeout=20)
        conn.request(method, path, body=body if body else None, headers=fwd_headers)
        resp = conn.getresponse()
        raw = resp.read()
        status = resp.status
        resp_hdrs = dict(resp.getheaders())
        conn.close()
    except Exception as e:                                     # noqa: BLE001
        log('!! 抓包转发失败 %s %s: %r' % (method, path, e))
        return None

    os.makedirs(CAPTURE_DIR, exist_ok=True)
    _CAP_SEQ[0] += 1
    name = os.path.basename(urllib.parse.urlsplit(path).path) or 'root'
    fn = os.path.join(CAPTURE_DIR, '%03d_%s_%s.json' % (_CAP_SEQ[0], method, name))
    try:
        with open(fn, 'w', encoding='utf-8') as f:
            json.dump({
                'method': method, 'path': path, 'official_url': '%s://%s%s' % (scheme, host, path),
                'req_headers': fwd_headers,
                'req_body_hex': body.hex() if body else '',
                'req_body_len': len(body) if body else 0,
                'status': status, 'resp_headers': resp_hdrs,
                'resp_body_len': len(raw), 'resp_body_hex': raw.hex(),
                'resp_body_head': raw[:200].decode('latin1', 'replace'),
            }, f, ensure_ascii=False, indent=1)
    except Exception as e:                                     # noqa: BLE001
        log('!! 抓包落盘失败: %r' % (e,))
    log('★★ 抓包 %s %s → %s://%s  HTTP %s  %d 字节 → %s'
        % (method, path, scheme, host, status, len(raw), os.path.basename(fn)))
    return raw


def answer_get_game_config(headers=None):
    """三类 host 全部指向我们自己的后端。这是「改域名接管」的唯一落点。"""
    if GC_MODE == 'relay':
        raw = relay_official_gc(headers)
        if raw is not None:
            return raw
    if GC_MODE == 'relay-rewrite':
        # L2 抓包模式：官方内容 + 我们自己的 host
        raw = relay_official_gc_rewrite(headers)
        if raw is not None:
            return raw
    body = {
        'errcode': 0,
        'notice': {'type': 0, 'msg': ''},
        'serverList': [{'host': BACKEND_HOST}],
        'updateList': [{'host': BACKEND_HOST}],
        'socketList': [{'host': BACKEND_HOST}],
    }
    if GC_MODE == 'official':
        # ★ 2026-10-20 抓包确定的**官方真实结构**（见 docs/10 §1.2.2）：
        #   {"errcode":0, "data":"<字符串化的 JSON>"}
        #   内层 JSON 按**渠道**分键（_common / huawei / …），每个渠道下才有
        #   api / notice / serverList / socketList / updateList。
        #   parserConfig 会按 GameConfig::channel 取对应渠道，取不到则回落 _common。
        #   之前把 serverList 放顶层 ⇒ 客户端解析不到 ⇒ 静默重试 5 次后放弃。
        inner = {
            '_common': {
                'TEXT_BXYGX': '不需要更新', 'TEXT_JCGX': '检测更新',
                'TEXT_JYSB': '解压失败', 'TEXT_JYWC': '解压完成',
                'TEXT_KSJY': '开始解压更新文件', 'TEXT_WZCW': '更新失败',
                'TEXT_XZSB': '更新失败', 'TEXT_XZWC': '下载完成', 'TEXT_ZRYX': '载入游戏',
                'api': {
                    'getPayStatusApi': BACKEND_HOST + 'v1/queryOrder',
                    'payBaseApi': BACKEND_HOST + 'v1/createOrder',
                    'payDataCallBackApi': '',
                    'postCheatSoftware': BACKEND_HOST + 'api/v5/count_multi_record',
                },
                'notice': {'msg': '', 'type': 1},
                'serverList': [{'host': BACKEND_HOST}, {'host': BACKEND_HOST}],
                'socketList': [{'host': SOCKET_HOST}],
                'updateList': [{'host': BACKEND_HOST}],
            }
        }
        log('★ 引导配置 get_game_config[official]：serverList/updateList/socketList → %s' % BACKEND_HOST)
        return enc_jhhu02({'errcode': 0, 'data': json.dumps(inner, ensure_ascii=False)})
    if GC_MODE == 'e3':
        # 诊断用：initConfig 的反汇编显示 `cmp w0,#3; b.eq <继续>`，即 errcode != 3 就重试。
        # 若把 errcode 置 3 后客户端能继续，即证实该契约。
        log('★ 引导配置 get_game_config[e3]：errcode=3')
        b3 = dict(body)
        b3['errcode'] = 3
        return enc_jhhu02(b3)
    if GC_MODE == 'minimal':
        # 诊断用：只给 errcode，看客户端是否报「not found serverList」。
        # 报 → 证明它在解析我们的应答（问题在结构）；不报 → 问题在解析之前。
        log('★ 引导配置 get_game_config[minimal]：只回 errcode')
        return enc_jhhu02({'errcode': 0})
    raw = json.dumps(body, ensure_ascii=False, separators=(',', ':')).encode('utf-8')
    if GC_MODE == 'plain':
        log('★ 引导配置 get_game_config[plain]：三类 host → %s' % BACKEND_HOST)
        return raw
    if GC_MODE == 'raw':
        import binascii as _b
        blob = _b.unhexlify(enc_jhhu02(body))
        log('★ 引导配置 get_game_config[raw]：三类 host → %s' % BACKEND_HOST)
        return blob
    log('★ 引导配置 get_game_config[hex]：三类 host → %s' % BACKEND_HOST)
    return enc_jhhu02(body)


def our_partitions():
    now = time.time()
    return {
        'errcode': 0,
        'data': {
            'list': [
                {'id': 1, 'partition_name': 'wudong', 'platform': 'android',
                 'channel': 'wudong', 'channel_num': 1,
                 'partition_title': '武动仙途 [1区]',
                 'partition_desc': '水墨江湖 · 我们自己的服务器',
                 'is_open': 'Y', 'should_select_migrate': False},
                {'id': 2, 'partition_name': 'wudong_2', 'platform': 'android',
                 'channel': 'wudong', 'channel_num': 2,
                 'partition_title': '武动仙途 [2区]',
                 'partition_desc': '来自我们服务端的分区',
                 'is_open': 'Y', 'should_select_migrate': False},
            ],
            'user': {'active_partition': 0},
        },
        'rand_t': now,
    }


def create_account_stub(headers):
    """★ `create_account` 的契约（从她的 `StartGameLayer.lua:20-159` 反推，实测同）：

        客户端把 **userid 放在请求头**里：
          userid = -1  -> 没有存档（新号）：只要求 errcode == 0，然后它去 downloadSaveData
          userid = -3  -> 有存档没账号：要求 errcode == 0 **且 data.userid**，它拿这个 userid 去 checkLogin
          userid >  0  -> 已有账号：只要 errcode == 0，然后 checkLogin
        其它 errcode 的语义：2/6/552 = 数据异常→重置；3/4 = 失败；201 = 弹面板(title/body)

    ★★ 2026-10-01 关键修复（老板："重启之后我玩的档案都没存上"）★★
      以前这里按 uuid 派生一个 userid（实测 = 934418），和角色档里那个 userid（783783）
      **不是同一个**。而存档文件名 = `md5(uuid|userid)`：
        · 上传时请求头带 934418 ⇒ 写到 `saves/6558f5aa763e373b.json`
        · 下次全新登录时请求头 userid 还是 0/783783 ⇒ 读到 `saves/4c79e148a9097e0f.json`
      ⇒ **上传和下发根本不是同一个文件**，进度永远回不来。
      私服只有老板一个人，身份就该只有一个：这里直接回 `PRIVATE_USERID`。
    """
    uid_hdr = (headers.get('userid') or '').strip()
    try:
        import fz_api.identity as _ID6
        n = int(_ID6.active_userid() or 0) or PRIVATE_USERID
    except Exception:                          # noqa: BLE001
        n = PRIVATE_USERID
    log('create_account 请求头 userid=%r -> 当前角色 userid=%d' % (uid_hdr, n))
    return {'errcode': 0, 'data': {'userid': n}, 'rand_t': time.time()}


def _canonical_save_key():
    """当前角色的 key（不含 .json）。

    ★ 2026-10-27：从“本机唯一存档位”改为 `active_role_id`；每个角色/存档位一份文件。
    """
    try:
        import fz_api.identity as _ID2
        return _ID2.active_role_id()
    except Exception:                          # noqa: BLE001
        return hashlib.md5(('%s|%s' % (PRIVATE_UUID, PRIVATE_USERID)).encode()).hexdigest()[:16]


def _canonical_save_path():
    try:
        import fz_api.identity as _ID2
        return _ID2.role_save_path()
    except Exception:                          # noqa: BLE001
        return os.path.join(SAVE_DIR, _canonical_save_key() + '.json')


SAVE_DIR = os.path.join(HERE, 'saves')
ROLE_DIR = os.path.join(HERE, 'roles')
SIGN_FILE = os.path.join(HERE, 'sign_state.json')
#: 累计签到“已领档位/交易回执”的独立小账（`sign_state.json` 仍是日期数组）。
SIGN_PRIZE_FILE = os.path.join(HERE, 'sign_prize_state.json')
SIGN_PRIZE_TIERS = (15, 30, 60)

# ★★★ 私服专用身份（2026-09-29 事故后的隔离措施）★★★
#   老板的**官方**放置江湖账号是 userid=9048719784 / uuid=guanfang62c827d2fbb9bc04b8ad4e10。
#   以前我们把这两个值原样下发给客户端、客户端又原样放进每个请求头，
#   于是任何一次"漏到官方"的请求都等于替老板本人操作官方账号。
#   现在：对外一律用这套私服自己的号；官方那两个值只存在于 roles/full.json 的原档里，
#   **下发时替换、不落盘**（所以不会动到角色档本身，也不会影响老板的角色数据）。
# ★ 2026-10-27：唯一副本在 `fz_api.identity`；这里只保留别名，禁止再新增副本。
try:
    import fz_api.identity as _ID
    PRIVATE_UUID = _ID.PRIVATE_UUID
    PRIVATE_USERID = _ID.PRIVATE_USERID
except Exception:                              # noqa: BLE001
    PRIVATE_UUID = 'guanfangd5056b85e3c2fffc729191fd'
    PRIVATE_USERID = 783783


def _sign_load():
    """已签到日期列表（我们服务端自己记账，签到才真的"签上了"）。"""
    try:
        with open(SIGN_FILE, encoding='utf-8') as f:
            return list(json.load(f))
    except Exception:                       # noqa: BLE001
        # 初始给最近 3 天已签，面板一打开就有"已签到"的绿勾
        return [time.strftime('%Y%m%d', time.localtime(time.time() - d * 86400))
                for d in (6, 5, 4)]


def _sign_add(date_str):
    lst = _sign_load()
    if date_str not in lst:
        lst.append(date_str)
        try:
            with open(SIGN_FILE, 'w', encoding='utf-8') as f:
                json.dump(lst, f, ensure_ascii=False)
        except OSError:
            pass
    return lst


def _sign_prize_load():
    """累计签到已领档位 + trans_id 回执（`{claimed:[15,...], tx:{trans:15}}`）。"""
    try:
        with open(SIGN_PRIZE_FILE, encoding='utf-8') as f:
            d = json.load(f)
        if isinstance(d, dict):
            d.setdefault('claimed', [])
            d.setdefault('tx', {})
            return d
    except Exception:                            # noqa: BLE001
        pass
    return {'claimed': [], 'tx': {}}


def _sign_prize_save(d):
    try:
        _save_write_atomic(SIGN_PRIZE_FILE,
                           json.dumps(d, ensure_ascii=False))
    except Exception as e:                       # noqa: BLE001
        log('[签到] 累计奖励账落盘失败：%s' % e)


def _sign_next_prize(history_count, claimed):
    """下一个未领的累计档位；都领完就停在最后一档。"""
    claimed = {int(x) for x in (claimed or []) if str(x).isdigit()}
    for t in SIGN_PRIZE_TIERS:
        if t not in claimed:
            return t
    return SIGN_PRIZE_TIERS[-1]


# ---------------------------------------------------------------------------
# 家园：房号 → 房型（`get_user_map` 要按这个生成地图）
# ---------------------------------------------------------------------------
HOMELAND_FILE = os.path.join(HERE, 'homeland.json')

try:
    import fz_homeland_map as homeland
except Exception as _e:                     # noqa: BLE001
    homeland = None
    print('[boot] 家园地图生成器加载失败：%s' % _e)


def _homesave(mid, fq_id):
    d = {}
    try:
        with open(HOMELAND_FILE, encoding='utf-8') as f:
            d = json.load(f)
    except Exception:                       # noqa: BLE001
        d = {}
    d[str(mid)] = fq_id
    d['default'] = fq_id
    try:
        # ★ 2026-11-25（接口审计 HLF-02）：房契账不能用裸 open('w')；
        #   掉电/崩溃留半截 JSON 会把房契回退成初始房型。走原子写 + lastgood。
        _save_write_atomic(HOMELAND_FILE, json.dumps(d, ensure_ascii=False))
    except Exception as _e:                       # noqa: BLE001
        log('房契账落盘失败（保留内存值）：%s' % _e)


def _homeland_name(fq_id):
    if not homeland:
        return '家园'
    t = homeland.find_fq(fq_id) or {}
    return re.sub(r'(HIY|NOR|HIW|HIG|HIR|HIB|CYN|YEL|PNK)', '', t.get('name') or '家园')


def _homeland_cost(fq_id):
    """房契价格（银票）—— 官方 `familylist.房契模板` 的 `cost`。

    实测档位：普通房屋 1500 / 简屋·秀筑 16000 / 豪宅 32000 / 特殊豪宅 50000
    （表里还有 6000 的历史档，攻略称其为已修复的 bug 档，照表下发）。
    """
    if not homeland:
        return 0
    t = homeland.find_fq(fq_id) or {}
    try:
        return int(t.get('cost') or 0)
    except (TypeError, ValueError):
        return 0


def _butler_loyalty():
    """管家的忠诚度（官方扩建门槛用：150 / 750 / 1800）。"""
    try:
        with open(_scoped_path('homeland_person_state.json'), encoding='utf-8') as _f:
            d = json.load(_f) or {}
        for e in (d.get('employees') or []):
            if isinstance(e, dict) and str(e.get('jobType')) == 'guanjia001':
                return int(float(e.get('defaultZhongCheng') or 0))
    except Exception:                              # noqa: BLE001
        pass
    return 0


def _homeland_address(fq_id):
    """地址文本：拿她 `房屋地皮` 里同号的 `place`+`name`，没有就自己编一个。"""
    if not homeland:
        return '扬州城'
    dp = homeland._tables()['dp']
    for _, v in dp.items():
        if v.get('dpId') == fq_id:
            return '%s%s' % (v.get('place') or '', v.get('name') or '')
    return '扬州城·%s' % _homeland_name(fq_id)


def _homeland_default():
    """这台机器上"老板的房"到底是哪个 fqId。

    顺序：`work/homeland.json` 的 default → 里面任意一条 → **最近一份上传存档里的 `fqId`**
    → `yangzhou001`。存档那条很关键：老板是先用旧版服务端买的房，
    存档里 `fq.mid` 是 0，只能靠 `fqId` 认房型。
    """
    try:
        with open(HOMELAND_FILE, encoding='utf-8') as f:
            d = json.load(f)
        if d.get('default'):
            return d['default']
        for k, v in d.items():
            if k.isdigit():
                return v
    except Exception:                       # noqa: BLE001
        pass
    try:
        files = sorted((os.path.join(SAVE_DIR, n) for n in os.listdir(SAVE_DIR)),
                       key=os.path.getmtime, reverse=True)
        for p in files[:5]:
            with open(p, encoding='utf-8', errors='replace') as f:
                m = re.search(r'"?fqId"?\s*[:=]\s*"?\[?\[?([A-Za-z0-9_]+)', f.read())
            if m and homeland and homeland.find_fq(m.group(1)):
                return m.group(1)
    except Exception:                       # noqa: BLE001
        pass
    return 'yangzhou001'


def _homeland_mid_for(fq_id):
    d = {}
    try:
        with open(HOMELAND_FILE, encoding='utf-8') as f:
            d = json.load(f)
    except Exception:                       # noqa: BLE001
        d = {}
    for k, v in d.items():
        if k.isdigit() and v == fq_id:
            return int(k)
    # ★★ 2026-10-01：**绝对不能用 `hash()`** —— Python 的字符串 hash 每个进程都不一样
    #   （PYTHONHASHSEED 随机），所以同一个人在两次登录会拿到**不同的 mid**，
    #   客户端 `Homeland.fq.mid` 和地图里的 mid 就对不上（管家不认人就是这么来的）。
    #   改成 md5 派生：同 fqId 永远同一个数。
    return 100 + (int(hashlib.md5(str(fq_id).encode('utf-8')).hexdigest()[:6], 16) % 900)


def _client_home_mid():
    """★ 玩家存档里写死的家园 mid（`Homeland.fq[1].mid`）——**这个才是权威值**。

    客户端 `BaseMap:isUserMap()`（`BaseMap.lua:4262`）判的是
        `tonumber(self.mid) == tonumber(fq.mid)`
    而 `fq` 就是存档里的 `Homeland.fq[1]`，`fq.mid` 是**买房那天客户端自己写下来的**。

    ★★ 2026-10-01 老板报「管家根本不认识我 / 这个家园不像我的 / 家园事务空白」：
      我们以前**自己现算**一个 mid（按 homeland.json 里第一条 yangzhou003 的键 → 559），
      而存档里是 640 ⇒ `isUserMap()` 恒为 false ⇒ `GuanJiaModule:entryMap`（:624）
      里的 `createInitialGuanJia` 压根不执行 ⇒ 管家那排按钮全都不出现。
      现在一律以**存档里的 mid** 为准。
    """
    try:
        with open(_canonical_save_path(), encoding='utf-8') as f:
            j = json.load(f)
        r = j[0] if isinstance(j, list) and j else j
        if not isinstance(r, dict):
            return 0
        hl = r.get('Homeland') or {}
        fq = hl.get('fq')
        # ★ `fq` 有三种形态都要认：表(dict) / 数组(list) / 混合（表里还留着数字键的老元素）。
        #   优先级：`fq.mid`（就是客户端 `Role:getHouseId()` 读的那个）> 老数组元素里的 mid。
        if isinstance(fq, dict):
            try:
                m = int(fq.get('mid') or 0)
            except (TypeError, ValueError):
                m = 0
            if m > 0:
                return m
            for k, v in fq.items():
                if str(k).isdigit() and isinstance(v, dict):
                    try:
                        m = int(v.get('mid') or 0)
                    except (TypeError, ValueError):
                        m = 0
                    if m > 0:
                        return m
        elif isinstance(fq, list):
            for it in fq:
                try:
                    m = int(it.get('mid') or 0)
                except (TypeError, ValueError, AttributeError):
                    m = 0
                if m > 0:
                    return m
    except Exception:                                                 # noqa: BLE001
        pass
    return 0


def _sticky_home_mid(fq_id=None):   # ★ 允许带参调用（调用点有 _sticky_home_mid(_fq_id)）
    """★ 家园 mid 必须**永远同一个**（2026-10-01 老板：离开家园再回去就"不像自己家"了）。

    客户端 `BaseMap:isUserMap()` 判的是 `usermap.mid == fq.mid`：
    两边只要有一次算得不一样（回家时重新拉房契/地图），管家那排
    「搬家/房屋事务/招募仆人/房屋改造/赏赐/户型图/仆人管理」就会集体消失。
    取值顺序：① 老板存档里记的 mid（`homeland_land_state.on_land.mid`，买房那天就定了）
              ② `homeland.json` 的 fq→mid 映射  ③ 现算一个并**写回 homeland.json** 固定下来。

    ★★ 2026-10-01 追加：**存档里 `Homeland.fq[1].mid` 优先于上面全部**（见 `_client_home_mid`）。
      否则 559 vs 640 对不上，`isUserMap()` 为 false ⇒ 管家不认人。
    """
    m = _client_home_mid()
    fq = fq_id or _home_fq()
    # ★★ 2026-12-09（扩建/改造重进消失）：同一张房契只认一个 mid。
    #   存档 mid 属于当前房契就优先；否则用 homeland.json 里该房契登记的 mid
    #   （买房时写入的那个），避免“买完房在旧 mid 里操作、下次用新 mid 读不到”。
    canon = _canonical_home_mid(m, fq)
    if canon:
        try:
            d = {}
            if os.path.isfile(HOMELAND_FILE):
                with open(HOMELAND_FILE, encoding='utf-8') as f:
                    d = json.load(f)
            if not isinstance(d, dict):
                d = {}
            if d.get(str(canon)) != fq:
                d[str(canon)] = fq
                d.setdefault('default', fq)
                with open(HOMELAND_FILE, 'w', encoding='utf-8') as f:
                    json.dump(d, f, ensure_ascii=False, indent=1)
        except Exception:                                             # noqa: BLE001
            pass
        if int(canon) != m:
            log('家园 mid 归一：存档 mid=%s → 当前房契 %s 的 mid=%s' % (m, fq, canon))
        return int(canon)
    if m > 0:
        # 顺手把这个 mid → 当前房契 登记进 homeland.json（地图生成要用）
        try:
            d = {}
            if os.path.isfile(HOMELAND_FILE):
                with open(HOMELAND_FILE, encoding='utf-8') as f:
                    d = json.load(f)
            if not isinstance(d, dict):
                d = {}
            if d.get(str(m)) != fq:
                d[str(m)] = fq
                d.setdefault('default', fq)
                with open(HOMELAND_FILE, 'w', encoding='utf-8') as f:
                    json.dump(d, f, ensure_ascii=False, indent=1)
        except Exception:                                             # noqa: BLE001
            pass
        return m
    try:
        with open(_scoped_path('homeland_land_state.json'), encoding='utf-8') as f:
            st = json.load(f)
        m = int((st.get('on_land') or {}).get('mid') or 0)
        if m > 0:
            return m
    except Exception:                                                  # noqa: BLE001
        pass
    fq = fq_id or _home_fq()
    m = int(_homeland_mid_for(fq))
    try:
        d = {}
        if os.path.isfile(HOMELAND_FILE):
            with open(HOMELAND_FILE, encoding='utf-8') as f:
                d = json.load(f)
        if not isinstance(d, dict):
            d = {}
        if str(m) not in d:
            d[str(m)] = fq
            with open(HOMELAND_FILE, 'w', encoding='utf-8') as f:
                json.dump(d, f, ensure_ascii=False, indent=1)
            log('★ 家（%s）mid 固定为 %d 并写回 homeland.json' % (fq, m))
    except Exception:                                                  # noqa: BLE001
        pass
    return m


# ---------------------------------------------------------------------------
# 家园「房屋管理」状态：改名 / 升级 / 管家门客 雇佣
#   （她客户端这些面板都在：FangJianGaiMingLayer 改名、HouseEnlarge*Layer 升级、
#     HomelandRoleEmployLayer 雇佣管家/门客、ServantRewardLayer 赏赐…）
# ---------------------------------------------------------------------------
HOME_FILE = os.path.join(HERE, 'homeland_state.json')


# ---------------------------------------------------------------------------
# 商城四个货架（限时 / 商城 / 关卡 / 神功）
# ---------------------------------------------------------------------------
# 老板报的真问题：「商城」四个页签只有前两个有货，**关卡和神功是空的**。
# 原因：以前只读 `boot_templates/api_v5_store_goods.json`（16 件），
# 而且把"关卡/神功"直接写成空表。
#
# 页签名是**客户端写死的**：`StoreLayer.lua:902` `{"限时","商城","关卡","神功"}`，
# 下标就是 `self.goodsType`（初值 2 = 商城）⇒ `data.list` 必须是这个顺序的 1..4 数组。
#
# 货架内容在她客户端里**没有一张"货架表"**（原版在服务端 DB），
# 所以按**她自己表里能表达该分类的字段**切，绝不自己编商品：
#   * 限时 = `storeItem.shangchengwupin` 里 `seeCondition == "限时礼包"`
#            （真价 688 元宝；点它走 `get_limit_package/<itemId>`）
#   * 关卡 = 同表 `seeCondition == "guanqiaLimit"`（副本 11-20/21-30/31-35/36-40/46-50，
#            真价 100/300/150/150/150 元宝）
#   * 商城 = 同表里有 `buyPrice`、不是"拜访物品"、也不是上面两类的（真货真价）
#   * 神功 = `shoplist.lua` 里 `itype == 5` 的 8 件书卷（复思之书/精研之书/超群之书…），
#            它们的 `itemId` 正是 `selfCreatedSkill/propMap.lua` 那 10 件自创武学道具
#            （也是 `inherit_skin` 的 `use_create_prop` / `use_improve_prop` 消耗的东西）
#            ★ **价格在原版服务端，客户端资源里没有** ⇒ 显示 0，不瞎编。
_STORE_SHELF_CACHE = {}

# ---------------------------------------------------------------------------
# 元宝到底是多少 —— **全服唯一真源**
# ---------------------------------------------------------------------------
# 老板报的 bug：「商城买东西之后元宝数量异常变动」。
# 根因是三处**各报各的**：
#   * `get_yuanbao`            写死 99999
#   * `get_store_list_4`       写死 99999（客户端 `StoreLayer.lua:107-108` 会
#                              `User:setRoleAttr("yuanbao", data.yuanbao)` **硬覆盖**本地的）
#   * `buy_goods_3`（shop_store）报的是**真钱袋**（`homeland_state.json["currency"]`）
# ⇒ 买之前显示 99999、买完那一下就变成真钱袋（当时是 5 千 4 百万）、再打开商城又跳回 99999。
# 修法：**三处都从 `items_currency` 那份唯一账本读**，谁也别写死。
def _purse_currency(kind='yuanbao', default=0, headers=None):
    """读货币余额。

    ★ 2026-10-21 统一记录处：改读**统一钱包** `data/users/<uuid>/wallet.json`
      （按账号隔离）。传 `headers` 才能定位账号；不传时退回 'default' 账号，
      再失败才读旧 `homeland_state.json`（仅兜底）。
    """
    # ★★ 2026-10-21（货币统一）：**不再**回退 `homeland_state.currency`。
    #   回退会让同一个数字在两个文件里各存一份，正是老板要消除的
    #   「服务器读取不同版本数据」。钱包不可用就返回 `default`（默认 0）。
    try:
        import fz_api.wallet as _W
        return int(_W.get(headers, kind, default))
    except Exception as e:                        # noqa: BLE001
        log('[钱包] 读取 %s 失败（按 %s 处理）：%s' % (kind, default, e))
        return default

# 她表里的商品名带颜色标记（`HIM冰糖葫芦` / `HIY福缘丹`…），商城里要显示干净名字
_COLOR_TAG = re.compile(r'(HIY|NOR|HIW|HIG|HIR|HIB|HIC|CYN|YEL|PNK|HIM|GRN|ORA|PUR|RED)')


def _strip_color(s):
    return _COLOR_TAG.sub('', str(s or '')).strip()


def _gift_bought_boot(iid):
    """官方礼包是否已买过（#19）—— 与 `shop_store._gift_mark` 同一份账。"""
    try:
        import fz_api.store as _ST
        d = _ST.load_user(None, 'gift_once', {})
        return bool((d.get('bought') or {}).get(str(iid)))
    except Exception:                              # noqa: BLE001
        return False


def _official_store_list():
    """内容层里的**官方** `get_store_list_4` 货架（按 docs/11 §5.1 的三层架构）。

    数据来源：`analysis/m1/jhserver/data/content/store.json`，由
    `scripts/fz_official_capture.py` 真抓 + `scripts/fz_apply_content.py` 应用。
    过期（>30 天）由 `fz_api.store.get_content` 自动拒载 ⇒ 这里会回 None，
    调用方回退到客户端表推导（并记日志）。

    ★ 返回的是**官方原样的 list**（4 个页签：限时 18 / 商城 11 / 关卡 6 / 神功 4），
      字段 `id/itemId/name/price/itype/number/icon` 全是官方给的，我们一件不加。
    """
    try:
        import fz_api.store as _ST
        d = _ST.get_content('store')
        ep = (d.get('endpoints') or {}).get('/api/v5/get_store_list_4')
        if not ep:
            return None
        data = (ep.get('payload') or {}).get('data') or {}
        lst = data.get('list')
        if isinstance(lst, list) and lst:
            # ★★ 必须**深拷贝**：`fz_api.store.get_content()` 带进程内缓存，
            #   返回的是同一份 list。调用方会往「商城」页签里追加私服特权商品、
            #   给限时特权写 `expired_time` —— 直接改就是**改缓存**，
            #   于是每来一次 `get_store_list_4` 货架就多 5 件（实测 15 → 39 → …）。
            import copy as _copy
            _lst = _copy.deepcopy(lst)
            # ★ 2026-10-23（#19）：给「只买一次」的两个礼包补上限购字段。
            #   客户端 `Store.lua:939-951` 只认 `limitCount/limitBoughtCount`；
            #   官方 payload 里没有 ⇒ 以前可以无限重复买。
            for _shelf in _lst:
                for _it in (_shelf.get('items') or []):
                    if _it.get('itemId') in ('xinshoulibao1', 'fangchenmigift1'):
                        _it['limitCount'] = 1
                        _it['limitBoughtCount'] = 1 if _gift_bought_boot(_it['itemId']) else 0
            return _lst
    except Exception as e:                            # noqa: BLE001
        log('[商城] 读官方内容层失败：%s' % e)
    return None


#: 「长期开放」哨兵 —— **照抄官方自己的写法**：`activity.json` 里 id=32 礼包兑换 /
#: id=1 首充 / id=86 每日任务 本来就是常驻，官方给的就是 `time='永久'` +
#: `remain_time=1859169599`（≈59 年，客户端 `ActionLayer.lua:1335-1347` 判
#: `remain_time > 259200` 决定这一行是正常色还是变灰 + 亮 `Image_end`）。
_ACT_FOREVER_REMAIN = 1859169599
_ACT_FOREVER_END = '2099-12-31 23:59:59'
_ACT_ANCIENT_START = '2016-01-01 00:00:00'


def _activity_forever(a):
    """把一条官方活动的**时间窗**改写成"长期开放"，其余字段一件不动。

    ★★ 2026-10-22 用户决策：「取消掉所有的相关时间限制，让玩家能够体会到所有任务和活动
      （包括往期），这样有些称号也能获取了」。

    ★ 为什么在**代码层出口**重写，而不是改 `data/content/activity.json`：
      内容层是"官方数据同步"的产物（`docs/11-official-data-sync-plan.md`），
      重新采集会把手改**静默覆盖**回去 —— 而且症状是"过几天活动又灰了"，极难归因。
      改在这里，重抓多少次都是常开，采集与呈现彻底解耦。

    ★ 采集快照里 19 个活动有 **12 个在采集后 10 天内到期**
      （id 72 → 10-25；89/168/124/92/113/120/95/127 → 10-29；19/101/163 → 10-31），
      不重写的话，11 月起活动页会一行行变灰。
    """
    if not isinstance(a, dict):
        return a
    b = dict(a)
    b['status'], b['is_open'] = 1, 1
    b['remain_time'] = _ACT_FOREVER_REMAIN
    b['time'] = '永久'
    b['end'] = _ACT_FOREVER_END
    # 「未开始」和「已结束」在客户端是**同一处理**（`ActivityCalendarLayer.lua:55-75`
    # 对 status 0 和 3 一样变灰），所以未来的 `start` 也要拉到过去。
    if str(b.get('start') or '') > _ACT_ANCIENT_START:
        b['start'] = _ACT_ANCIENT_START
    return b


def _official_activity_list():
    """内容层里的**官方**活动上架清单（19 个，字段与 `ActionLayer:createOneRow` 完全吻合）。

    官方每条都给齐了客户端要的全部字段：
      `id / activity_id / name / time / remain_time / desc / gift / status / is_open`
    —— 所以整段照用，不再自己拼；**只把时间窗改写成长期开放**（见 `_activity_forever`）。
    """
    try:
        import fz_api.store as _ST
        d = _ST.get_content('activity')
        ep = (d.get('endpoints') or {}).get('/api/v5/get_spring_festival_list')
        if not ep:
            return None
        lst = (ep.get('payload') or {}).get('data')
        if isinstance(lst, list) and lst:
            # ★ 2026-12-06：官方源码里有配置、但采集快照没上架的两个活动。
            #   `tenyearslogin` 由 fz_api/anniversary_login.py 实现，
            #   `maskitemschange` 由 fz_api/item_recycle.py 实现；
            #   `activity_id` 必须与模块常量一致（客户端 setActionId 原样回传）。
            have = {str(a.get('activity_id') or '') for a in lst if isinstance(a, dict)}
            for extra in (
                {'id': 200, 'activity_id': 'tenyearslogin', 'name': '十载共此约',
                 'desc': '登录累计奖励', 'gift': ''},
                {'id': 201, 'activity_id': 'maskitemschange', 'name': '画影楼',
                 'desc': '面具回收', 'gift': ''},
            ):
                if extra['activity_id'] not in have:
                    lst = list(lst) + [extra]
            return [_activity_forever(a) for a in lst]
    except Exception as e:                            # noqa: BLE001
        log('[活动] 读官方内容层失败：%s' % e)
    return None


def _official_sign():
    """内容层里的**官方**签到数据（赛季/起止/补签价/奖品阈值）。

    官方实测值（2026-10-21）：`beginDate=20261021 endDate=20261208 seasonId=75
    prizeId=15 yuanbao=20`。`signedList`/`historySignCount` 是**账号维度**的，
    仍由私服自己记（官方那份是给它们的新号的空值）。

    ★★ 2026-10-22：**只重写赛季起止**。`beginDate` 必须 ≤ 今天，否则客户端
      `getMarkMap` 提前 return、整块签到面板空白；`endDate` 一过（2026-12-08）
      同样整页空。这两个日期是"赛季窗口"，不是玩家的签到进度，改掉不丢任何状态。
      `seasonId` / `prizeId` / 奖品阈值仍照用官方值。
    """
    try:
        import fz_api.store as _ST
        d = _ST.get_content('sign')
        ep = (d.get('endpoints') or {}).get('/api/v5/get_sign_list')
        if not ep:
            return None
        data = (ep.get('payload') or {}).get('data')
        if isinstance(data, dict) and data.get('beginDate'):
            b = dict(data)
            # ★ 2026-11-25（接口审计 F-01）：客户端从 beginDate 起画 49 格，
            #   且 `createDate > 格子日期` 就置灰。以前 beginDate=20160101、
            #   createDate 仍是官方 20261019 ⇒ 49 格全灰、今天不在网格里。
            #   改为“今天-6 天”的滚动窗口，并把 createDate 压到 1970，
            #   保证今天格存在且可点。
            b['beginDate'] = time.strftime(
                '%Y%m%d', time.localtime(time.time() - 6 * 86400))
            b['endDate'] = '20361231'
            b['createDate'] = '19700101'
            return b
    except Exception as e:                            # noqa: BLE001
        log('[签到] 读官方内容层失败：%s' % e)
    return None


def _store_shelves():
    if _STORE_SHELF_CACHE:
        return _STORE_SHELF_CACHE
    import fz_luatable
    res = _fz_res('store')
    try:
        items = fz_luatable.load_lua_table(os.path.join(res, 'storeItem.lua'))
        shop = fz_luatable.load_lua_table(os.path.join(res, 'shoplist.lua'))
    except Exception as _e:                       # noqa: BLE001
        log('[商城] 读她两张店表失败：%s' % _e)
    else:
        mall = items.get('shangchengwupin') or {}
        shops = shop.get('Sheet1') or {}
        by_item = {}
        for k, v in shops.items():
            if isinstance(v, dict) and v.get('itemId'):
                by_item.setdefault(str(v['itemId']), (str(k), v))
        out = {'限时': [], '商城': [], '关卡': [], '神功': []}
        for k, v in mall.items():
            if not isinstance(v, dict) or not v.get('buyPrice'):
                continue
            item_id = str(v.get('id') or k)
            gk, gv = by_item.get(item_id, ('', {}))
            row = {
                'id': gk or item_id, 'itemId': item_id,
                'name': _strip_color(v.get('name') or gv.get('name') or item_id),
                'dsc': v.get('dsc') or v.get('itemDesc') or gv.get('dsc') or '',
                'icon': gv.get('icon') or '',
                'price': int(v.get('buyPrice') or 0),
                'priceUnit': v.get('priceUnit') or 'yuanbao',
                'number': 1, 'itype': gv.get('itype') or 1,
            }
            cond = str(v.get('seeCondition') or '')
            if cond == '限时礼包':
                # ★ 原版「限时」是一排**礼包**（老板截图），不是单件 `xianshilibao`。
                #   这里跳过，改由下面那张原版清单生成。
                continue
            elif cond == 'guanqiaLimit':
                # ★ 这些 `fuben11-20` 之类的**不是**「关卡」页签的货（我一开始猜错了，
                #   老板拿原版截图纠正：那页卖的是"卷"）。它们也不进商城，跳过。
                continue
            elif str(v.get('itype')) != '拜访物品':
                # ★ 只有**在 `shoplist` 里查得到**的才能上架。
                #   客户端买东西是拿我给的 `id` 去 `get_goods/<id>`，服务端要能把它
                #   归一成 shoplist 键；不在 shoplist 的（`meirongwan`/`fuyuandan`…
                #   44 件里有 35 件）会直接 errcode 1 ⇒ 老板看到的
                #   「获得商品数据出错。」就是这个。宁可少上，不能上买不了的。
                if not gk:
                    continue
                out['商城'].append(row)
        # ---------------------------------------------------------------
        # 关卡页签 = **卷**（老板提供的原版截图 + 她自己的 `newmap/map/world.lua`）
        # ---------------------------------------------------------------
        # `world.lua` 是权威表：`{id=volume_N, name=卷名, includeMap="fbA;fbB;…"}`。
        # 原版「关卡」页签列的就是 volume_2..volume_7 六个卷（和截图**逐个对上**：
        #   声震武林卷 / 柳玄风卷上 / 柳玄风卷下 / 章作之卷 / 折掌镇海卷 / 藏锋破阵卷）。
        # ★ 价格：她客户端资源里**没有**卷的价（原版在服务端），
        #   下面这 6 个价取自**老板给的原版截图**（100/150/150/200/100/100），是真数据不是编的。
        #   剩下没截到的卷（鹊起无名卷/八方风雨卷/门派卷/家园卷/活动卷）不给价、也不上架。
        _VOL_PRICE = {
            '声震武林卷': 100, '柳玄风卷上': 200, '柳玄风卷下': 150,
            '章作之卷': 150, '折掌镇海卷': 100, '藏锋破阵卷': 100,
        }
        # 原版显示带括号：`柳玄风卷(上)`（`world.lua` 里写的是"柳玄风卷上"）
        def _vol_label(nm):
            for suf in ('上', '下'):
                if nm.endswith(suf) and len(nm) > 1:
                    return '%s(%s)' % (nm[:-1], suf)
            return nm
        try:
            world = fz_luatable.load_lua_table(
                _fz_res('newmap', 'map', 'world.lua'))
        except Exception as _e2:                  # noqa: BLE001
            world = []
            log('[商城] 读 world.lua 失败：%s' % _e2)
        for v in (world or []):
            if not isinstance(v, dict):
                continue
            nm = str(v.get('name') or '')
            if nm not in _VOL_PRICE:
                continue
            out['关卡'].append({
                'id': str(v.get('id') or ''), 'itemId': str(v.get('id') or ''),
                'name': _vol_label(nm),
                # 卷没有自己的图标（不在 shoplist 里）⇒ 借用她书卷类的卷轴图，
                # 不然客户端画出来是个缺省金球（老板就是看到金球才问的）
                'icon': 'Image/UI/StoreUI/shujuan1.png',
                'dsc': '包含关卡：%s' % str(v.get('includeMap') or '').replace(';', '、'),
                'price': _VOL_PRICE[nm], 'priceUnit': 'yuanbao',
                # ★ 2026-10-03 修「商场买了关卡解锁不了」：客户端
                #   `StoreLayer:aftreBuyGoodsSuccess` 只在 **itype==11** 时写
                #   `m_volume[itemId]=true`（章节解锁的全部动作）；itype=5 走普通物品
                #   分支把卷塞进背包、m_volume 永远不写。原版发的就是 11。
                'number': 1, 'itype': 11,
            })
        # ---------------------------------------------------------------
        # 限时页签 = **一排礼包**（老板提供了原版截图）
        # ---------------------------------------------------------------
        # 她 `map/mapItemAttr/Items.lua` 里有几百件 `限时礼包(XX)` / `每日礼包` /
        # `兵器秘籍礼包`…（`libao` + 编号），**但基本没有 `buyPrice`**（价在原版服务端）。
        # 下面这 8 件的**名字和价都取自老板给的原版截图**（真数据）：
        #   限时礼包(桂秋)588 / (商吕)588 / (竹春)488 / 兵器秘籍礼包388 /
        #   拳脚秘籍礼包388 / 轻内秘籍礼包388 / 新秀礼包258 / 每日礼包158
        # 截图里还有 `名士礼包(中秋)/(秋分)`，被截断看不到价 ⇒ **不上架**（不编价）。
        # 图标：她客户端 `Image/UI/StoreUI/` 下**没有礼包图**（只有卷轴 juanzhou/shujuan
        # 和元宝图）⇒ 借卷轴图，不然画出来是缺省金球。
        # ---------------------------------------------------------------
        # 「限时」页签 = 合体武学宝箱（**不容易获取**的那一批）
        # ---------------------------------------------------------------
        # 老板 2026-09-28 指示：一半放「限时」、一半放「神功」，
        #   **限时放不容易获取的**。
        # 切分见 `fz_api/combo_box.py` 的 `HARD_IDS` / `EASY_IDS`：
        #   难 = 残篇礼盒 / 器名即武学名的失传神功专箱 / 活动礼包（64 个）
        #   易 = 每日福袋系列（58 个）
        # ⚠️ 判据是**箱子类型**（表里没有 dropScheme 等来源字段），属可辩护近似。
        #
        # ★ 老板 2026-09-28 追加指示：**神功与限时的物品互换**
        #   ⇒ 「限时」放**易**（每日福袋 58），「神功」放**难**（残篇礼盒 64）。
        #
        # 旧注释保留（以免重蹈）：曾把 16 个活动礼包（`libao*`）摆这里，
        #   但它们**内容物在客户端不存在**（`Items.lua` 只有 id+name、
        #   `Rewards.lua` 查不到）⇒ 开了是空的 ⇒ 老板裁定"宁可不卖也不卖空壳"，
        #   那次整栏清空。现在的箱子都是**内容物齐全**的合体箱（`rwId` 已补残页）。
        #
        # ★★ 2026-10-21 重做「限时」栏（用户决策：完整同步官方商品列表）。
        #   原先这里是 `test_pack_shelf_rows(groups=('general',))` —— 自造测试礼包，
        #   其 itemId 依赖我们自己往客户端 `Items.lua` 追加的条目；M3 换回官方原表后
        #   这些条目没了 ⇒ 买了必弹「无法找到该资源」。该批已整批停用
        #   （`shop_store.TEST_PACKS_ENABLED = False`）。
        #   现在「限时」= **官方限时礼包入口**（`storeItem` 里唯一 `seeCondition='限时礼包'`
        #   的 `xianshilibao`，客户端 `StoreLayer.lua:511` 会为它单独开 `NewXianShiLayer`）
        #   + 合体武学宝箱（**易**的那批，物品全部落在客户端 10 张物品表里，实测 0 报错）。
        #   四个页签名是客户端写死的（`StoreLayer.lua:902`），顺序不能动。
        try:
            import fz_api.shop_store as _ss0
            out['限时'] = _ss0.official_store_rows('limit')
        except Exception as _le:                  # noqa: BLE001
            log('[商城] 限时（官方限时礼包入口）上架失败：%s' % _le)
            out['限时'] = []
        try:
            import fz_api.combo_box as _cb0
            out['限时'] = out['限时'] + _cb0.combo_shelf_rows()
        except Exception as _ce:                  # noqa: BLE001
            log('[商城] 限时（合体宝箱·易）上架失败：%s' % _ce)

        # ---------------------------------------------------------------
        # ★★「神功」页签 = 合体武学宝箱（老板 2026-09-28 定的设计）
        # ---------------------------------------------------------------
        # 设计：**一个箱子 = 一门武学的全套书页 + 该武学全部主动技能残页**，
        #   一开就把这门武学练到底。统一 500 元宝。
        # 数据/开箱逻辑见 `fz_api/combo_box.py`（10 个先做，122 个可做）。
        #
        # 为什么 itype=10 而不是 12：`:362` 的 12 是"神功虚拟物品"⇒**不进背包**；
        #   宝箱必须真进背包才能开 ⇒ 走 10（`:366` else ⇒ `addItemCount`）。
        #
        # ⚠️ 旧注释（保留以免重蹈）：`shoplist.itype==5` 那 8 件（复思之书/精研之书/
        #   江湖令…，键 400011–400018）的 itemId **不在客户端认的 10 张 sheet 里**，
        #   一买就报「无法找到该资源」。所以那一批不上架，改上我们的合体箱。
        #   四个页签名是客户端写死的（`StoreLayer.lua:902`），第 4 格必须留着。
        # ---------------------------------------------------------------
        # ★★「书页礼包」（一门武学一个，1 银两、不限购）+「武学总纲」
        # ---------------------------------------------------------------
        # 物品本体在**客户端表**里（`Items.lua` 的 `testpack_books_*` + `Rewards.lua` 的 rid），
        # 这里只负责上架 / 报价；买完真进背包，玩家点开才发书页（开箱是客户端本地行为）。
        # ★ 2026-10-01 老板：原来那 64 个「合体武学宝箱」和新书页包**重合**（它们的武学
        #   100% 都在 172 个书页包里）⇒ 不再上架，神功栏只留书页包（代码保留可回滚）。
        try:
            import fz_api.combo_box as _cb
            out['神功'] = _cb.hard_shelf_rows()
        except Exception as _te:                  # noqa: BLE001
            log('[商城] 神功（合体宝箱·难）上架失败：%s' % _te)
            out['神功'] = []
        for k in out:
            out[k].sort(key=lambda r: r['price'])
        _STORE_SHELF_CACHE.update(out)
        log('[商城] 货架：限时 %d / 商城 %d / 关卡 %d / 神功 %d'
            % (len(out['限时']), len(out['商城']), len(out['关卡']), len(out['神功'])))
        return _STORE_SHELF_CACHE
    # 读表失败就退回老模板，至少别让面板空着
    tpl = load_template('api_v5_store_goods') or []
    _STORE_SHELF_CACHE.update({'限时': tpl[:3], '商城': tpl[3:],
                               '关卡': [], '神功': []})
    return _STORE_SHELF_CACHE


def _home_load():
    d = {}
    try:
        with open(HOME_FILE, encoding='utf-8') as f:
            d = json.load(f)
    except Exception:                       # noqa: BLE001
        d = {}
    d.setdefault('name', None)              # 玩家改过的宅院名
    d.setdefault('fqId', None)              # 升级后的房契模板
    d.setdefault('employees', [])           # 已雇佣的管家/门客/仆人
    # ★★ 2026-10-21（货币统一）：这里原来 `setdefault('currency', {yinpiao:200000,
    #   yuanbao:99999, money:200000})` —— 每次读家园账本都会**重新造一份钱袋**，
    #   于是"旧账永远存在"且"没钱的人被顶成有钱"。货币唯一入口是 `fz_api.wallet`。
    d.pop('currency', None)
    return d


def _home_save(d):
    try:
        # ★ 2026-11-25（接口审计 HLF-02）：`homeland_state.json` 同时被
        #   `homeland_land.ctx.save_json` 原子写；这里也必须原子写，否则
        #   裸 open('w') 的中间态会被 `_home_load` 静默当成 {}。
        _save_write_atomic(HOME_FILE, json.dumps(d, ensure_ascii=False))
    except Exception as _e:                       # noqa: BLE001
        log('家园主档落盘失败（保留内存值）：%s' % _e)
    return d


def _home_name(fq_id):
    """玩家改过就用改过的名字（`rename_home`）。"""
    st = _home_load()
    return st.get('name') or _homeland_name(fq_id or _homeland_default())


def _client_home_fq():
    """玩家存档里 `Homeland.fq.fqId`（与 `_client_home_mid` 同一个对象）。"""
    try:
        with open(_canonical_save_path(), encoding='utf-8') as f:
            j = json.load(f)
        r = j[0] if isinstance(j, list) and j else j
        if not isinstance(r, dict):
            return ''
        fq = (r.get('Homeland') or {}).get('fq')
        candidates = []
        if isinstance(fq, dict):
            candidates.append(fq)
        elif isinstance(fq, list):
            candidates.extend(x for x in fq if isinstance(x, dict))
        for item in candidates:
            fq_id = str(item.get('fqId') or '').strip()
            if fq_id:
                return fq_id
    except Exception:                                                 # noqa: BLE001
        pass
    return ''


def _home_mids_for_fq(fq_id):
    """`homeland.json` 里登记到同一张房契下的所有 mid（升序去重）。"""
    fq_id = str(fq_id or '').strip()
    if not fq_id:
        return []
    try:
        with open(_scoped_path('homeland.json'), encoding='utf-8') as f:
            d = json.load(f)
    except Exception:                                                 # noqa: BLE001
        d = {}
    if not isinstance(d, dict):
        return []
    mids = []
    seen = set()
    # ★ 保留写入顺序：买房时 `_homesave(new_mid)` 先写，随后旧图 mid 才被补登记；
    #   `mids[0]` 因此是**买房分配的那个 mid**，不能再按数字大小排序（会把 35 当成新家）。
    for key, value in d.items():
        key = str(key)
        if key.isdigit() and str(value) == fq_id and key not in seen:
            seen.add(key)
            mids.append(key)
    return mids


def _canonical_home_mid(request_mid='', fq_id=None):
    """同一张房契只认**一个** mid —— 房间/改造/扩建记录都按它落盘。

    ★★ 2026-12-09（「扩建/改造后的房间重进会消失」根因）：
      买房时服务端按 fqId 派生一个新 mid（如 654），客户端可能还拿旧 map.mid（如 35）
      去 `get_user_map`；服务端把 35 也登记成同一张房契后，玩家在 35 里扩建/改造，
      下次登录客户端改用存档里的新 `fq.mid=654` 请求 → 只读到 654 的旧拷贝。
      这里固定：存档自己的 mid 若属于当前房契就优先；否则用 `homeland.json` 里
      该房契**最早登记**的 mid（买房时写入的那个），再退请求 mid / 现算 mid。
    """
    fq_id = str(fq_id or _home_fq() or '').strip()
    mids = _home_mids_for_fq(fq_id)
    save_mid = _client_home_mid()
    if save_mid > 0 and str(save_mid) in mids:
        return str(save_mid)
    if mids:
        return mids[0]
    request_mid = str(request_mid or '').strip()
    if request_mid and request_mid != '0':
        return request_mid
    if fq_id:
        return str(_homeland_mid_for(fq_id))
    return ''


def _home_fq():
    """当前生效的房契 id（升级会换）。"""
    st = _home_load()
    return st.get('fqId') or _homeland_default()


def _read_own_home():
    """**玩家实际拥有的**房子（没买房就是空表）。

    ★ 与 `_home_fq()` 的区别：后者会回落到默认房型（用于"没房子也能进家园"的兜底），
      而 `get_house_store_list` 的 `isBuy` 必须反映**真实是否已购**，
      否则客户端会弹「购买新的房屋将会替换你之前的房屋…」。
    """
    try:
        st = _home_load()
        fq = st.get('fqId') or ''
        return {'fqId': fq} if fq else {}
    except Exception:                            # noqa: BLE001
        return {}


def _home_roomnum(fq_id):
    if not homeland:
        return 9
    t = homeland.find_fq(fq_id) or {}
    return t.get('roomnum') or 9


# ---------------------------------------------------------------------------
# ★★ 掮客购房货架（2026-10-21 补）
# ---------------------------------------------------------------------------
# 她 `BuyHouseLayer:refreshList(is_refresh)`（`PurchaseLayer/BuyHouseLayer.lua:134-170`）
# 上行 `{npcId, is_refresh}`，回调读：
#   `data.list`（房型数组）/ `data.isBuy` / `data.point`（银票）
#   `data.removeYb` → **本次实际扣了多少元宝**（:154 弹「刷新成功，消耗N元宝」）
#   `data.costYb`   → **下次刷新要多少元宝**（`setTextDesc`：0 ⇒ 文案「此次刷新免费」）
# 老实现把 152 条房契模板**整表**发下去、`removeYb/costYb` 恒 0 ⇒ 刷新按钮点了不扣钱、
# 列表也不变（"每天0点自动刷新"的机制完全没实现）。
# 现在：每个掮客每天只摆 `HOUSE_OFFERS` 种户型，每天 0 点自动换一批；
#       当天首次刷新免费，之后每次 `HOUSE_REFRESH_YB` 元宝。
HOUSE_OFFERS = 4
HOUSE_REFRESH_YB = 20
HOUSE_SHOP_FILE = os.path.join(HERE, 'house_shop_state.json')


def _house_shop_state():
    try:
        with open(HOUSE_SHOP_FILE, encoding='utf-8') as f:
            st = json.load(f) or {}
    except Exception:                            # noqa: BLE001
        st = {}
    if not isinstance(st, dict):
        st = {}
    st.setdefault('npcs', {})
    return st


def _house_shop_save(st):
    try:
        tmp = HOUSE_SHOP_FILE + '.tmp'
        with open(tmp, 'w', encoding='utf-8') as f:
            json.dump(st, f, ensure_ascii=False)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, HOUSE_SHOP_FILE)
    except Exception as e:                       # noqa: BLE001
        log('写购房货架失败：%s' % e)


def _house_offers(st, npc_id, fq_ids, reroll=False):
    """取（必要时重掷）某个掮客当天的 `HOUSE_OFFERS` 种户型。

    同一天同一个掮客**反复开面板看到的是同一批**（确定性洗牌），只有跨天或显式刷新才换。

    ★ 洗牌种子必须带上 `refresh` 计数：只用 `npcId+日期` 的话，
      「刷新」拿到的还是同一批（第一次写就踩到了 —— 点了刷新列表纹丝不动）。
    """
    npcs = st.setdefault('npcs', {})
    day = time.strftime('%Y-%m-%d')
    node = npcs.get(npc_id)
    fresh = (not isinstance(node, dict) or node.get('day') != day
             or not isinstance(node.get('offers'), list) or not node['offers'])
    if fresh:
        # ★ 新建当天货架**不算一次刷新** —— 否则她第一次开面板就看到
        #   `costYb = 20`（"或花费20元宝"），而官方口径是**当天首次免费**。
        node = {'day': day, 'refresh': 0, 'offers': []}
    if reroll:
        node['refresh'] = int(node.get('refresh') or 0) + 1
    if fresh or reroll or not node.get('offers'):
        pool = list(fq_ids)
        random.Random('%s|%s|%d' % (npc_id, day, int(node.get('refresh') or 0))).shuffle(pool)
        node['offers'] = pool[:HOUSE_OFFERS]
        node['day'] = day
    npcs[npc_id] = node
    return node


def _persons_state():
    """`homeland_person_state.json` —— **雇员名册的真账本**（`fz_api.homeland_person` 写的）。

    ★★ 2026-10-21（审计）：宿主这几条兜底分支原来读 `homeland_state.json.employees` ——
      那是**另一份**、只有本文件的兜底分支写过的旧账。两本账并存 ⇒
      改名面板的 `pnum`、招募列表的"已雇"标记都跟府上真实人数对不上
      （"同一个人出现在每个家"就是这个双账造成的）。这里统一改读真账本。
    """
    try:
        with open(_scoped_path('homeland_person_state.json'), encoding='utf-8') as f:
            st = json.load(f) or {}
    except Exception:                          # noqa: BLE001
        return {'employees': [], 'lists': {}}
    if not isinstance(st, dict):
        st = {}
    st.setdefault('employees', [])
    st.setdefault('lists', {})
    return st


def _save_persons_state(st):
    """写回**雇员真账本**（宿主兜底分支用；真流程由 `homeland_person` 自己写）。"""
    try:
        p = _scoped_path('homeland_person_state.json')
        tmp = p + '.tmp'
        with open(tmp, 'w', encoding='utf-8') as f:
            json.dump(st, f, ensure_ascii=False)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, p)
        return True
    except Exception as e:                     # noqa: BLE001
        log('写雇员账本失败：%s' % e)
        return False


def _persons_of_mid(mid):
    """府上**当前这个家**的人（`mid` 明确对不上的不算；老数据没记 mid 的照算）。"""
    want = str(mid or '')
    out = []
    for e in (_persons_state().get('employees') or []):
        if not isinstance(e, dict):
            continue
        m = str(e.get('mid') or '')
        if want and m and m != want:
            continue
        out.append(e)
    return out


def _hire_list(npc_id):
    """雇佣候选列表（内容用她自己的门客/仆人模板，缺表就退化成通用三条）。"""
    hired = {str(e.get('objId') or e.get('rwId'))
             for e in _persons_of_mid(_sticky_home_mid())}
    out = []
    base = [('guanjia001', '管家', 500, 'yuanbao'), ('puren001', '仆人', 100, 'yinpiao'),
            ('menke001', '门客', 300, 'yinpiao'), ('puren002', '粗使丫头', 80, 'yinpiao'),
            ('menke002', '护院武师', 400, 'yinpiao')]
    for i, (jt, nm, price, unit) in enumerate(base):
        obj = '%s_%s' % (npc_id or 'npc', i + 1)
        out.append({'objId': obj, 'hid': 0, 'jobType': jt, 'name': nm,
                    'price': price, 'price_unit': unit,
                    'state': 1 if obj in hired else 0})
    return out



#   ★ 关键：**内容是她客户端自己抽的**（`IntelligenceManager:getIntelligenceList` 的
#     `errcode == 2` 分支：从 `script.others.qingbaoku`（235 条）× `qingbaomoban`（4 模板）
#     里随机抽，然后 `uploadIntelligenceData` 传上来）。服务端只要当好"当天的账本"：
#       未上传 → errcode 2（她抽完会自己传上来）
#       已上传未买 → errcode 1 + price/currency_type（她弹购买框）
#       已买 → errcode 0 + intelligence_list（面板就渲染出来了）
# ---------------------------------------------------------------------------
INTEL_FILE = os.path.join(HERE, 'intelligence.json')


def _scoped_path(name):
    """按当前 active role 解析宿主直接读写的文件（迁移后不再是全局单例）。"""
    try:
        import fz_api.scopes as _S
        return _S.path(None, name)
    except Exception:                              # noqa: BLE001
        return os.path.join(HERE, name)


def _refresh_scoped_paths():
    """请求开始时刷新宿主侧路径常量（切档/重置/导入后立即生效）。"""
    global SIGN_FILE, SIGN_PRIZE_FILE, HOMELAND_FILE, HOME_FILE, HOUSE_SHOP_FILE, INTEL_FILE
    SIGN_FILE = _scoped_path('sign_state.json')
    SIGN_PRIZE_FILE = _scoped_path('sign_prize_state.json')
    HOMELAND_FILE = _scoped_path('homeland.json')
    HOME_FILE = _scoped_path('homeland_state.json')
    HOUSE_SHOP_FILE = _scoped_path('house_shop_state.json')
    INTEL_FILE = _scoped_path('intelligence.json')


def _intel_load():
    d = {}
    try:
        with open(INTEL_FILE, encoding='utf-8') as f:
            d = json.load(f)
    except Exception:                       # noqa: BLE001
        d = {}
    today = time.strftime('%Y%m%d')
    if d.get('day') != today:               # 跨天 ⇒ 今天的还没上传
        d = {'day': today, 'uploaded': False, 'bought': False,
             'intelligence_list': [], 'technique_list': [],
             'currency_type': 1, 'price': 0}
    return d


def _intel_save(d):
    try:
        with open(INTEL_FILE, 'w', encoding='utf-8') as f:
            json.dump(d, f, ensure_ascii=False, indent=1)
    except OSError:
        pass
    return d


def _intel_entries(ids, read):
    """★ 应答里的 `intelligence_list` 条目必须是 **`{id, is_read}` 对象**，
      不是裸 id！`IntelligencePresenter:listSort`（:30-43）会读
       `a.is_read` / `a.id` 排序 ⇒ 给裸数字就 `attempt to compare two nil values`（已实测）。
       （上传上来的是裸 id 数组，服务端负责包成对象。）"""
    rd = {str(x) for x in (read or [])}
    out = []
    for i in (ids or []):
        out.append({'id': i, 'is_read': 1 if str(i) in rd else 0})
    return out


# 技巧类情报（江湖秘辛）—— 她表里 `qingbaoku` 有 50 条 `type == 3`（全部 open=1），
# 但 `qingbaomoban` 那 4 个模板的 `technique_open` **全是 0**，所以她客户端
# `_create_technique_IntelligenceList` 直接 return {} ⇒ 上传的 technique_list 是空的
# ⇒ 江湖秘辛面板一片空白。这里由**服务端补上**（内容仍然全部来自她那 50 条）。
_TECH_CACHE = {'ids': None}


def _intel_technique_ids():
    if _TECH_CACHE['ids'] is None:
        ids = []
        try:
            import fz_luatable
            p = os.path.join(_fz_res('others'), 'qingbaoku.lua')
            t = fz_luatable.load_lua_table(p)
            t = t.get('Sheet1') or t
            for v in t.values():
                if isinstance(v, dict) and v.get('type') == 3 and v.get('open') == 1:
                    ids.append(v.get('id'))
            ids = [i for i in ids if i is not None]
        except Exception as e:              # noqa: BLE001
            log('情报：技巧类表读不出来（%s），江湖秘辛将为空' % e)
        _TECH_CACHE['ids'] = sorted(ids)
    return _TECH_CACHE['ids']


def _intel_seed_techniques(n=14):
    """给江湖秘辛塞一页多一点的起手内容（一页 7 条，给 14 条 ⇒ 翻页按钮也是活的）。"""
    ids = _intel_technique_ids()
    if not ids:
        return []
    random.shuffle(ids)
    return ids[:n]

# 角色来源：official = 客户端自己上传的那份（你官方账号的原样）；
#           ours     = 我们自己的角色档（work/roles/full.json，功能全开）
ROLE_MODE = 'official'
# 主界面皮肤：她 `UISkinlistConfig` 里的 uiId —— default / uijiemian1…6
# （对应她自己的资源 `Image/UI/SkinUI/Skin_N/*`；客户端在 ControllLayer:startGame 里按 usedUiId 切）
OUR_SKIN = 'uijiemian1'


def _decode_client_body(body):
    """客户端上行正文是 `JMForLua:encrypt(data,"FZJH03")`；用本会话 key 解出明文。"""
    if not body:
        return None
    try:
        return fzc.decrypt(body).decode('utf-8', 'replace')
    except Exception:                       # noqa: BLE001
        return None


def _sanitize_save_plain(plain):
    """把角色档里的 `NaN/inf/超大数` 归一；返回 `(text, changed_count)`。"""
    try:
        obj = json.loads(plain) if isinstance(plain, (str, bytes)) else plain
        obj, n = __import__('fz_api.role_data', fromlist=['role_data']).sanitize_numbers(obj)
        if n:
            return json.dumps(obj, ensure_ascii=False, allow_nan=False), n
        # 即便没改，也确认能被严格 JSON 读写（不接受 NaN/Infinity）。
        json.dumps(obj, ensure_ascii=False, allow_nan=False)
        return plain, 0
    except Exception:                                  # noqa: BLE001
        return plain, 0


def _load_role_save_with_fallback(path):
    """读活档；坏 JSON / 坏数值时回退 `<path>.lastgood`，并净化返回值。

    返回 `(role, path_used)`；都没读到返回 `(None, '')`。
    """
    import fz_api.role_data as _rd
    for cand in (path, path + '.lastgood'):
        if not cand or not os.path.exists(cand):
            continue
        try:
            with open(cand, encoding='utf-8') as _f:
                _doc = json.load(_f)
            _role = _doc[0] if isinstance(_doc, list) and _doc else _doc
            if not isinstance(_role, dict):
                continue
            _role, _fixed = _rd.sanitize_numbers(_role)
            if _fixed:
                log('读档：%s 已净化 %d 个非有限/超上限数值'
                    % (os.path.basename(cand), _fixed))
            if cand != path:
                log('★ 读档：活档损坏，已回退 lastgood %s'
                    % os.path.basename(cand))
            return _role, cand
        except Exception as _e:                        # noqa: BLE001
            log('读档失败（%s）：%s' % (os.path.basename(cand), _e))
    return None, ''


def _save_write_atomic(path, text):
    """存档落盘：先写临时文件再 `os.replace` —— 中途崩溃不会留下半截 JSON。

    ★ 2026-11-23（坏档导致登录网络错误）：
      * 落盘前净化 NaN/inf/超大数，并用 `allow_nan=False` 严格校验；
      * 旧档有效时先留一份 `<path>.lastgood`，新档异常时下载端可回退。
    ★ 2026-11-25 复查：返回**实际写入的文本**。下发响应必须和落盘用同一份
      净化结果，否则 1e13 这类值会出现“响应 1e13 / 落盘 1e12”的分叉。
    """
    text, _fixed = _sanitize_save_plain(text)
    if _fixed:
        log('存档落盘：已净化 %d 个非有限/超上限数值（%s）' % (_fixed, os.path.basename(path)))
    # 严格校验，坏 JSON / NaN 绝不覆盖活档。
    json.dumps(json.loads(text), ensure_ascii=False, allow_nan=False)
    if os.path.exists(path):
        try:
            with open(path, encoding='utf-8') as _f:
                _old = json.load(_f)
            json.dumps(_old, ensure_ascii=False, allow_nan=False)
            _lg = path + '.lastgood'
            _tmpg = _lg + '.tmp'
            with open(_tmpg, 'w', encoding='utf-8') as _g:
                json.dump(_old, _g, ensure_ascii=False, allow_nan=False)
                _g.flush()
                os.fsync(_g.fileno())
            os.replace(_tmpg, _lg)
        except Exception as _e:                        # noqa: BLE001
            log('存档 lastgood 备份失败（继续写新档）：%s' % _e)
    tmp = path + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        f.write(text)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)
    return text


def _save_quarantine(plain, why):
    """可疑/损坏的上行存档**不许覆盖活档**，挪到 `saves/_quarantine/` 留证。"""
    d = os.path.join(SAVE_DIR, '_quarantine')
    try:
        os.makedirs(d, exist_ok=True)
    except OSError as e:
        log('隔离目录创建失败：%s' % e)
        return ''
    import uuid
    p = os.path.join(d, 'upload_%d_%s.json' % (time.time_ns(), uuid.uuid4().hex))
    try:
        with open(p, 'x', encoding='utf-8') as f:
            f.write(plain or '')
    except Exception as e:                             # noqa: BLE001
        log('隔离存档写入失败：%s' % e)
        return ''
    log('存档上传被隔离（%s）-> saves/_quarantine/%s (%d 字节)'
        % (why, os.path.basename(p), len(plain or '')))
    return p


_UPGRADE_TABLES = {}


def _upgrade_level(kind, space):
    """背包/仓库**格数 → 配置档 id**（#8）。

    `Bag:correctLevelTrue(level)` / `WareHouse:correctLevelTrue(level)` 只在登录回包
    带 `bag_level` / `warehouse_level` 时才执行。以前一个都不发 ⇒ 客户端 `_BagLevel`
    保持构造值 1000，点「升级」就是"90 格 → 35 格还倒扣钱"。

    只在格数**精确命中**配置档时返回 id；命中不了宁可不发（客户端会按 weight 反查）。
    """
    rel = ('others', 'bagUpgrade.lua') if kind == 'bag' else ('others', 'wareHouseUpgrade.lua')
    title = '背包' if kind == 'bag' else '仓库'
    if kind not in _UPGRADE_TABLES:
        rows = {}
        try:
            import fz_luatable
            t = fz_luatable.load_lua_table(_fz_res(*rel)) or {}
            rows = t.get(title) or {}
        except Exception:                          # noqa: BLE001
            rows = {}
        _UPGRADE_TABLES[kind] = rows
    try:
        want = int(float(space))
    except (TypeError, ValueError):
        return None
    hit = []
    for lid, row in (_UPGRADE_TABLES[kind] or {}).items():
        if not isinstance(row, dict):
            continue
        try:
            if int(float(row.get('bagcount'))) == want:
                hit.append(int(float(lid)))
        except (TypeError, ValueError):
            continue
    return max(hit) if hit else None


def _save_looks_valid(plain):
    """上行存档是不是一份**像样的角色档**（防止空表/半截 JSON 覆盖活档）。"""
    try:
        d = json.loads(plain)
    except Exception:                                  # noqa: BLE001
        return False, '不是合法 JSON'
    role = d[0] if isinstance(d, list) and d else d
    if not isinstance(role, dict) or not role:
        return False, '角色体不是非空对象'
    if not (role.get('name') or role.get('lv') or role.get('userid')):
        return False, '缺少 name/lv/userid'
    return True, ''


def _clamp_save_times(plain):
    """把存档里的"开始时间"钳到当前时刻（#1 数据同步）。

    打坐 / 读书的收益 = `now - startTime`，完全由客户端本地时间参与计算。
    客户端时钟被改到未来时，`startTime` 会变成未来值 ⇒ 下次结算 `interval` 巨大
    ⇒ 离线收益无限放大。这里只做**上限**钳制（保留历史值），不改正常离线结算：
      * `role.read_book.startTime`
      * `role._flags["打坐时间"]`
    返回 (可能被改写后的明文, 是否改动)。
    """
    try:
        d = json.loads(plain)
    except Exception:                                  # noqa: BLE001
        return plain, False
    role = d[0] if isinstance(d, list) and d else d
    if not isinstance(role, dict):
        return plain, False
    ceiling = time.time() + 60.0
    changed = False

    def _clamp(v):
        # 有些客户端把这两个时间写成**字符串**；一并处理，否则钳制形同虚设。
        if isinstance(v, str):
            try:
                v = float(v)
            except (TypeError, ValueError):
                return None
        if isinstance(v, bool) or not isinstance(v, (int, float)):
            return None
        if v > ceiling or v < 0:
            return int(min(max(v, 0), ceiling))
        return None

    rb = role.get('read_book')
    if isinstance(rb, dict):
        nv = _clamp(rb.get('startTime'))
        if nv is not None:
            rb['startTime'] = nv
            changed = True
    flags = role.get('_flags')
    if isinstance(flags, dict):
        nv = _clamp(flags.get('打坐时间'))
        if nv is not None:
            flags['打坐时间'] = nv
            changed = True
    if not changed:
        return plain, False
    return json.dumps(d, ensure_ascii=False), True


def _merge_gm_shenbing_fields(plain):
    """收档时保留服务端已有的 GM 神兵展示字段（实现在 `role_data`，可离线测）。"""
    import fz_api.role_data as _rd
    return _rd.merge_gm_shenbing_fields(plain, _canonical_save_path())


def _to_int(v, d=0):
    try:
        return int(float(v))
    except (TypeError, ValueError):
        return d


def _storage_box_bonus(uid):
    """家园储物箱给仓库加的格数（读 shop_store_state.json 的持有列表）。

    ★ 2026-10-27：`shop_store_state` 是混合文件；迁移后账号键在根、角色键在
      `roles/<role_id>/state/`。这里必须走 scopes 合并读取，否则储物箱容量恒 0。
      另外购买记账用的 userid 与角色档 userid 可能不同（783783 vs 783787），
      两个键都试，只有一个玩家时直接取唯一键。
    """
    try:
        import fz_api.shop_store as _ss
        import fz_api.scopes as _S

        class _SC:
            deps = {'here': HERE}

        st = _S.load(_SC(), _ss.STATE, {}) or {}
        boxes = st.get('storage_boxes') if isinstance(st.get('storage_boxes'), dict) else {}
        rows = boxes.get(str(uid)) or []
        if not rows:
            try:
                import fz_api.role_data as _rd
                rows = boxes.get(str(_rd.uid(None))) or []
            except Exception:                          # noqa: BLE001
                rows = []
        if not rows and len(boxes) == 1:
            only = next(iter(boxes.values()))
            rows = only if isinstance(only, list) else []
        caps = _ss.storage_boxes()
        bonus = 0
        for b in rows:
            if not isinstance(b, dict):
                continue
            iid = str(((b.get('extra') or {}).get('itemId')) or b.get('itemId') or '')
            bonus += _to_int((caps.get(iid) or {}).get('addCapacity'), 0)
        return bonus
    except Exception:                                      # noqa: BLE001
        return 0


def _apply_storage_ck(role):
    """`ckLimit` 至少 = baseCkLimit + 储物箱容量；只抬不降。"""
    if not isinstance(role, dict):
        return role
    uid = str(role.get('userid') or PRIVATE_USERID)
    bonus = _storage_box_bonus(uid)
    base = _to_int(role.get('baseCkLimit'), 30) or 30
    cur = _to_int(role.get('ckLimit'), base)
    target = max(cur, base + bonus)
    if target != cur:
        role['ckLimit'] = target
    return role


def _sync_storage_ck_plain(plain):
    """上传存档前把储物箱容量并进 ckLimit（防客户端旧档把 502 打回 500）。"""
    try:
        doc = json.loads(plain) if isinstance(plain, (str, bytes)) else plain
        role = (doc[0] if isinstance(doc, list) and doc and isinstance(doc[0], dict)
                else doc)
        if not isinstance(role, dict):
            return plain
        _apply_storage_ck(role)
        return json.dumps(doc, ensure_ascii=False)
    except Exception:                                      # noqa: BLE001
        return plain


def save_upload(headers, body, path=''):
    import fz_api.save_transfer as _st
    import fz_api.wallet as _wallet
    with _st._LOCK, _wallet._wallet_lock(headers):
        return _save_upload_locked(headers, body, path)


def _save_upload_locked(headers, body, path=''):
    """`upload_user_file_3/<类型>/<作弊码>`（还有 `_4`/`_5` 变体）

    契约（`HttpManager.lua:165-190`）：`status==200 且 errcode==0 且 data.primeryKey ~= nil`
    时客户端把 `primeryKey` 记到存档里。我们顺手把这份存档**解密后存在我们服务端**
    （`work/saves/<uuid>.json`）——这就是"存档由我们持有"的第一块。

    ★★ 2026-10-21 安全闸（审计发现）：
      `_4` 是客户端专门用来上传**"本地存档已损坏/无用"**的通道
      （`Account.lua:181-200`：上传失败/无用时才走），正文可能是 `{}`、
      半截 dict、甚至原始字符串。原实现照单全收 ⇒ 一个空表就能把
      lv=462 的活档覆盖成 `[{userid:…}]`。现在：
        * `_4` 一律**不进活档**，只隔离留证，回 errcode 0 让客户端继续
          「删本地 → 重新下载」流程；
        * `_3`/`_5` 先做形状校验，不像角色档同样隔离。
    """
    os.makedirs(SAVE_DIR, exist_ok=True)
    key = _canonical_save_key()
    if key in ('', 'empty', 'legacy'):
        log('存档上传：当前存档位为空/尚未建号，忽略本次上传（key=%r）' % key)
        return {'errcode': 0, 'data': {'primeryKey': key}, 'rand_t': time.time()}
    plain = _decode_client_body(body)
    raw_plain = plain

    if not plain:
        log('存档上传：正文没解出明文（len=%d），仍回 primeryKey' % len(body or b''))
        return {'errcode': 0, 'data': {'primeryKey': key}, 'rand_t': time.time()}

    if '_4' in (path or ''):
        _save_quarantine(plain, 'upload_user_file_4 = 损坏/无用存档通道')
        return {'errcode': 0, 'data': {'primeryKey': key}, 'rand_t': time.time()}

    # ★ 2026-11-25（接口审计 CMP-08）：`_5` 的客户端语义是「载入异常反馈」
    #   （`Game.lua:415-433` → `uploadLocalUserData('fankui')`），正文是当时的
    #   整份角色档。它**不是**正常存档上传；按活档落盘会用问题档覆盖上一份好档。
    #   与 `_4` 一样只隔离留证，回 errcode 0 不阻塞客户端。
    if 'upload_user_file_5' in (path or ''):
        _save_quarantine(plain, 'upload_user_file_5 = 载入异常反馈通道（只留证，不覆盖活档）')
        return {'errcode': 0, 'data': {'primeryKey': key}, 'rand_t': time.time()}

    # ★ 2026-10-26：客户端 Lua 的 json 库会把单引号转义成 `\'`，而 JSON 规范
    #   不允许这种转义 —— 只要存档里任何一个字符串带单引号（例如错误信息
    #   "bad argument #3 to \'min\'"），整份存档就会被判「不是合法 JSON」并隔离，
    #   服务端状态从此停在旧值（精力/背包对不上的根源）。落盘前先温和修复。
    if isinstance(plain, str) and "\\'" in plain:
        plain = plain.replace("\\'", "'")
        log('存档里的 \\\' 转义已修正（客户端 json 库的兼容处理）')

    ok, why = _save_looks_valid(plain)
    if not ok:
        _save_quarantine(plain, why)
        return {'errcode': 0, 'data': {'primeryKey': key}, 'rand_t': time.time()}
    # 坏值（NaN/inf/超大）先净化再走身份/钱包对账；否则后续所有比较都可能失真。
    # ★ 2026-11-25 复查：钱包对账需要**净化前**的货币字段来识别 non-finite
    #   并走 409 可继续分支；只保留原文用于判定，不改变落盘内容。
    _pre_sanitize_plain = plain
    plain, _fixed = _sanitize_save_plain(plain)
    if _fixed:
        log('存档上传：净化 %d 个非有限/超上限数值' % _fixed)
    import fz_api.identity as _upload_identity
    _upload_doc = json.loads(plain)
    _upload_role = (_upload_doc[0] if isinstance(_upload_doc, list) else _upload_doc)

    # ★ 2026-11-20（玩家反馈：新版本导入存档后提示「存档属于其他角色」）：
    #   导入刚完成时，客户端本地仍是**旧角色**；它的第一次上传 userid 必然
    #   与刚导入的 active 不同。旧顺序先做身份校验 ⇒ 直接回「其他角色」，
    #   客户端不会走 importPending 的重新下载分支，导入看起来失败。
    #   pending 必须先判：未带 receipt 一律回「导入待恢复，请重新下载」。
    _import_receipt = ''
    try:
        import fz_api.save_transfer as _st
        _pending, _why = _st.pending_active(HERE)
        if _pending:
            _receipt = _st.pending_receipt(HERE)
            if _upload_role.get('m_fzImportReceipt') != _receipt:
                log('存档上传：导入待恢复，旧角色上传已挡下（uid=%r）'
                    % _upload_role.get('userid'))
                return {'errcode': 409, 'errmsg': '导入存档待恢复，请重新下载',
                        'data': {'importPending': True, 'saveStored': False},
                        'rand_t': time.time()}
            _import_receipt = _receipt
        elif _why:
            log('旧版 import_pending 已清除：%s' % _why)
    except Exception as _e:
        # Never silently lose progress because the protection marker is unreadable.
        log('导入保护检查异常（放行本次上传）：%s' % _e)

    # A delayed upload from another character must never be relabelled as the
    # active character before checking its identity.
    try:
        _upload_uid = int(_upload_role.get('userid') or 0)
    except (TypeError, ValueError):
        _upload_uid = -1
    # ★ 2026-11-20：上传者 userid 能对应到档案槽时，先修复残留/错位的
    #   active_role.json（旧指针会出现「存档属于其他角色」的假 409）。
    if _upload_uid > 0:
        _upload_identity.reconcile_active_userid(_upload_uid)
        # 指针被修正后 canonical key 会变；必须重算，否则下面的
        # `key != _canonical_save_key()` 会把这份**有效上传**当切角请求丢掉。
        key = _canonical_save_key()
    _active_uid = int(_upload_identity.active_userid() or 0)
    # A delayed upload from another character must never be treated as this
    # character's installed role.
    if _active_uid and _upload_uid != _active_uid:
        _save_quarantine(raw_plain, '角色 userid 与当前角色不一致')
        return {'errcode': 409, 'errmsg': '存档属于其他角色，未覆盖当前角色',
                'rand_t': time.time()}


    # ★ #1：打坐/读书的 startTime 不允许落在未来（客户端改表可无限刷离线收益）
    plain, _clamped = _clamp_save_times(plain)
    if _clamped:
        log('存档时间戳已钳制到当前时刻（打坐/读书 startTime 未来值）')

    # ★ 2026-10-26：GM 神兵描述/特效字段以服务端旧档为准，防止客户端旧实体覆盖
    plain = _merge_gm_shenbing_fields(plain)
    # ★ 2026-10-26：储物箱容量并进 ckLimit，防客户端旧档把 502 打回 500
    plain = _sync_storage_ck_plain(plain)
    if key != _canonical_save_key():
        log('存档上传：角色已切换，忽略旧请求（%s）' % key)
        return {'errcode': 0, 'data': {'primeryKey': key}, 'rand_t': time.time()}
    # ★★ 2026-10-30：经脉天赋（印记）镜像。客户端把 `m_meridianImprintings`
    #   写空（旧档/导入/异常）时，先用服务端镜像补回去再落盘；只有客户端
    #   `_rev` 增长才是"玩家主动清空"。镜像见 `fz_api/meridian.py` 顶部注释。
    try:
        _ij = json.loads(plain) if isinstance(plain, (str, bytes)) else plain
        _ir = (_ij[0] if isinstance(_ij, list) and _ij and isinstance(_ij[0], dict)
               else (_ij if isinstance(_ij, dict) else None))
        if isinstance(_ir, dict):
            import fz_api.meridian as _MR
            _act, _why = _MR.note_imprintings_at(HERE, _ir)
            if _act == 'restored':
                plain = json.dumps(_ij, ensure_ascii=False)
                log('★ 收档：经脉天赋为空，已用服务端镜像补回（%s）' % _why)
            elif _act == 'cleared':
                plain = json.dumps(_ij, ensure_ascii=False)
                log('★ 收档：经脉天赋按玩家主动清空处理（%s）' % _why)
    except Exception as _e:
        log('经脉天赋镜像对账失败（按原样落盘）：%s' % _e)
    # ★ 2026-10-28：书匣坏行归一（补 literaryId / 去重 / 剔除典籍表里没有的行）。
    #   书匣打不开的根因之一是旧行只有 itemId 没有 literaryId；客户端直接
    #   `getLiteraryById(nil).name` 崩掉。收档时就修，避免坏行一直传下去。
    try:
        _lj = json.loads(plain) if isinstance(plain, (str, bytes)) else plain
        _lr = _lj[0] if isinstance(_lj, list) and _lj and isinstance(_lj[0], dict) \
            else (_lj if isinstance(_lj, dict) else None)
        if isinstance(_lr, dict):
            import fz_api.role_data as _rdn
            if _rdn.normalize_literary_box(_lr):
                # 书匣归一可能剔除查不到典籍的坏行 —— 写前留一份证据。
                try:
                    import shutil as _sh
                    _old = _canonical_save_path()
                    if os.path.isfile(_old):
                        _bd = os.path.join(HERE, 'backups')
                        os.makedirs(_bd, exist_ok=True)
                        _sh.copy2(_old, os.path.join(
                            _bd, 'literary_normalize_%s.json'
                            % time.strftime('%Y%m%d_%H%M%S')))
                except Exception:                  # noqa: BLE001
                    pass
                plain = json.dumps(_lj, ensure_ascii=False)
                log('★ 收档：书匣坏行已归一（literaryId/count/exp）')
    except Exception as _e:
        log('书匣归一失败（按原样落盘）：%s' % _e)

    # ★ 2026-10-27：角色档 `userid` 必须与当前 active 角色一致，否则置回。
    #   客户端 `ArchiveLayer` 拿 `role.userid` 和存档位元数据做字面比较；
    #   下发时改它会把当前位显示成“未使用”。
    try:
        import fz_api.identity as _ID3
        _au = _ID3.active_userid()
        _uj = json.loads(plain) if isinstance(plain, (str, bytes)) else plain
        _ur = _uj[0] if isinstance(_uj, list) and _uj and isinstance(_uj[0], dict) \
            else (_uj if isinstance(_uj, dict) else None)
        if isinstance(_ur, dict) and _au > 0:
            if _ur.get('userid') != _au:
                log('存档上传：角色 userid %s -> %s（跟随 active 角色）'
                    % (_ur.get('userid'), _au))
                _ur['userid'] = _au
                plain = json.dumps(_uj, ensure_ascii=False)
    except Exception as _e:                    # noqa: BLE001
        log('存档上传 userid 同步失败（按原文落盘）：%s' % _e)

    if key != _canonical_save_key():
        log('存档上传：落盘前角色已切换，忽略旧请求（%s）' % key)
        return {'errcode': 0, 'data': {'primeryKey': key}, 'rand_t': time.time()}
    # 对账与存档落盘串行，不能让较早的上传在较新的上传之后覆盖角色档。
    try:
        import fz_api.role_data as _rd
        import fz_api.wallet as _wallet
        _uj = json.loads(plain) if isinstance(plain, (str, bytes)) else plain
        _ur = _uj[0] if isinstance(_uj, list) and _uj and isinstance(_uj[0], dict) \
            else (_uj if isinstance(_uj, dict) else None)
        with _wallet._wallet_lock(headers):
            if key != _canonical_save_key():
                raise _rd.WalletSyncConflict('角色已切换')
            try:
                # ★ 2026-11-25 复查：净化会把 NaN 变成 0，若直接对账会被当成
                #   一次 100% 本地消费而清空钱包。这里先用**净化前**的角色档
                #   跑一次 _sync_values：non-finite/坏币值会抛
                #   WalletSyncConflict(preserve_progress=True)，走下面的 409
                #   「货币尚未对账」分支，钱包保持原值。
                try:
                    _pre_doc = (json.loads(_pre_sanitize_plain)
                                if isinstance(_pre_sanitize_plain, (str, bytes))
                                else _pre_sanitize_plain)
                    _pre_role = (
                        _pre_doc[0] if isinstance(_pre_doc, list) and _pre_doc
                        and isinstance(_pre_doc[0], dict)
                        else (_pre_doc if isinstance(_pre_doc, dict) else None))
                    if isinstance(_pre_role, dict):
                        _rd._sync_values(_pre_role)
                except _rd.WalletSyncConflict:
                    raise
                except Exception:                  # noqa: BLE001
                    pass
                _ad = _rd.reconcile_wallet_from_role(_ur, headers)
                _handshake = None
                if not isinstance(_ur.get(_rd.WALLET_SYNC_FIELD), dict):
                    if not _active_uid or _upload_uid != _active_uid:
                        raise _rd.WalletSyncConflict('upload identity is not confirmed')
                    _handshake = _rd.issue_upload_baseline(_ur, headers)
            except _rd.WalletSyncConflict as _conflict:
                # ★★ 2026-11-07（退出后「网络错误 / 原档已隔离」死锁）：
                #   旧 sequence / 旧 token 的上传不可能比服务器已保存的档更新，
                #   但客户端（尤其是启动阶段 `User` 尚未 init、sequence 不递增）
                #   会把同一份旧档反复送上来。以前回 409 且 localContinueAllowed=false
                #   ⇒ 玩家永远进不了游戏；现在按“过期快照”忽略：不落盘、不隔离、
                #   不记冲突，回 errcode 0 让客户端正常进入。真正的进度以服务器
                #   活档为准，下一次带新 sequence 的上传会照常落盘。
                if getattr(_conflict, 'stale', False):
                    log('存档上传：忽略过期快照并重新发基线（%s）' % _conflict)
                    _resync = None
                    try:
                        if _active_uid and _upload_uid == _active_uid:
                            _resync = _rd.issue_upload_baseline(
                                _ur, headers, unresolved=False, force=True)
                    except Exception as _reissue_err:      # noqa: BLE001
                        log('过期快照重发基线失败（仅忽略本次上传）：%s' % _reissue_err)
                    # ★ 2026-12-03：stale 分支**不落盘**（旧 sequence 不能覆盖活档），
                    #   但 `saveStored` 仍表示“钱包基线已重发、客户端可继续”，
                    #   与既有 `test_wallet_reconcile_fix` 契约一致。
                    #   依赖“服务端已真正落盘”的客户端闸门（藏衣阁/悬兵洞）
                    #   改为同时检查 `staleUpload`，见 CangYiGeModel/XuanBingDongModel。
                    return {'errcode': 0,
                            'data': {'primeryKey': key,
                                     'saveStored': bool(_resync),
                                     'staleUpload': True,
                                     'resynced': bool(_resync),
                                     'walletSync': _resync},
                            'rand_t': time.time()}
                _quarantined = _save_quarantine(raw_plain, '钱包未对账: %s' % _conflict)
                _legacy_conflict = str(_conflict) in (
                    'unversioned archive differs from wallet',
                    'unversioned archive has no ordering proof')
                if _quarantined and (_conflict.preserve_progress or _legacy_conflict):
                    _rd.record_wallet_conflict(headers, _quarantined, _conflict)
                _handshake = None
                if _quarantined and _legacy_conflict and _active_uid and _upload_uid == _active_uid:
                    _handshake = _rd.issue_upload_baseline(_ur, headers, unresolved=True)
                _progress_saved = False
                if (_quarantined and _conflict.preserve_progress and
                        _rd.preserve_conflicted_role(_ur, headers)):
                    _save_write_atomic(_canonical_save_path(), plain)
                    _progress_saved = True
                return {'errcode': 409,
                        'errmsg': ('角色进度已保存，货币尚未对账，请保留原档并核对' if _progress_saved
                                   else '存档货币尚未对账，原档已隔离，请保留客户端存档' if _quarantined
                                   else '存档货币尚未对账，隔离失败，请保留客户端存档'),
                        'data': {'primeryKey': key, 'saveStored': False,
                                 'progressStored': _progress_saved,
                                 'conflictStored': bool(_quarantined),
                                 'walletUnresolved': bool(_quarantined and (
                                     _conflict.preserve_progress or _legacy_conflict)),
                                 'localContinueAllowed': bool(_quarantined and _active_uid and
                                     _upload_uid == _active_uid and (
                                         _progress_saved or bool(_handshake))),
                                 'walletSync': _handshake},
                        'rand_t': time.time()}
            _save_write_atomic(_canonical_save_path(), plain)
            if _import_receipt:
                _st.complete_pending(HERE, _import_receipt)
        log('存档已收到并落盘 saves/%s.json (%d 字节)，钱包变动 %s'
            % (key, len(plain), _ad))
    except Exception as _e:
        _quarantined = _save_quarantine(raw_plain, '钱包对账失败: %s' % _e)
        log('存档上传未保存（隔离%s）：%s' % ('成功' if _quarantined else '失败', _e))
        _msg = ('存档货币与钱包冲突，已保留原档，请联系管理员核对' if _quarantined
                else '存档货币与钱包冲突，原档隔离失败，请保留客户端存档')
        # ★ 2026-11-10 复查：对账抛**意外异常**（磁盘/序列化/未知 bug）时旧响应
        #   没有 `data` ⇒ 客户端 `startGameUpload` 判失败 ⇒ 启动页无限
        #   「网络错误, 请重试」。原档已隔离、钱包未确认但没丢档，让客户端带本地档
        #   继续（下一次上传重新对账）比锁死安全；日志里保留异常原文。
        return {'errcode': 409, 'errmsg': _msg,
                'data': {'primeryKey': key, 'saveStored': False,
                         'conflictStored': bool(_quarantined),
                         'localContinueAllowed': bool(_quarantined and _active_uid and
                                                      _upload_uid == _active_uid)},
                'rand_t': time.time()}
    _result = {'primeryKey': key, 'saveStored': True}
    if _handshake:
        _result['walletSync'] = _handshake
    return {'errcode': 0, 'data': _result, 'rand_t': time.time()}




def _clear_client_cache():
    """★ v23：启动时清掉**客户端资源缓存**，让"覆盖安装"也能跑到最新的 Lua。

    客户端把上一版的 Lua 缓存在 `files/updatePath_android_2.1.02/`（还有 `luaTablePath/`），
    而我们的 md5 清单里 deploy 是空的（离线包的正确配方）⇒ 它**永远不会去刷新**这些缓存
    ⇒ 我改的 Role_Attr/礼包脚本在客户端那边还是旧版（老板实测："商店里买了打开没效果"）。
    这两个目录是纯缓存，删掉后客户端会从 APK 重新解出来（存档在 files/jhserver/ 下，不受影响）。
    """
    files = None
    try:
        files = os.path.dirname(HERE.rstrip('/\\'))
    except Exception:                                                 # noqa: BLE001
        return
    if not files or not os.path.isdir(files):
        return
    n = 0
    for name in os.listdir(files):
        if name.startswith('updatePath') or name == 'luaTablePath':
            p = os.path.join(files, name)
            try:
                shutil.rmtree(p)
                n += 1
                log('★ 清掉客户端资源缓存：%s（客户端会从 APK 重新解，存档不受影响）' % name)
            except Exception as e:                                    # noqa: BLE001
                log('清缓存失败 %s：%s' % (name, e))
    return n


try:
    pass   # FZ_NO_CACHE_CLEAR 不再清缓存（会触发版本检查 404）
except Exception:                                                     # noqa: BLE001
    pass

def _seed_once():
    """★ v22：把包里的 `seed/`（首次安装的呆呆档/家园/各类进度）**只在目标不存在时**铺出来。

    为什么要：App 现在每次启动都从 APK 重解压服务端（治"覆盖安装不生效"），
    而解压是整体覆盖 —— 如果进度文件还放在包根，每次启动都会被打回打包快照
    （老板实测："重新登录存档就变回去、房子没了"）。
    现在包里只留 `seed/`，运行时文件（saves/ homeland*.json *_state.json）解压碰不到，
    首次安装由这里铺一次，之后就一直是玩家自己的进度。
    """
    seed = os.path.join(HERE, 'seed')
    if not os.path.isdir(seed):
        return
    n = 0
    for dp, _dn, fn in os.walk(seed):
        rel = os.path.relpath(dp, seed)
        dst_dir = HERE if rel == '.' else os.path.join(HERE, rel)
        try:
            os.makedirs(dst_dir, exist_ok=True)
        except Exception:                                             # noqa: BLE001
            continue
        for f in fn:
            src = os.path.join(dp, f)
            dst = os.path.join(dst_dir, f)
            if os.path.exists(dst):
                continue
            try:
                shutil.copy2(src, dst)
                n += 1
            except Exception:                                         # noqa: BLE001
                pass
    if n:
        log('★ 首次铺底：从 seed/ 铺出 %d 个文件（存档/家园/进度）' % n)


_seed_once()

# ★ 2026-10-27：角色作用域迁移（一次性，失败自动回旧路径）。
#   只有服务端根目录存在 `ROLE_SCOPE_MIGRATE` 标记或环境变量 FZ_ROLE_MIGRATE=1
#   才执行；迁移前完整备份，identity.json 最后写，失败不会切到半套新目录。
try:
    import fz_api.role_migrate as _RM
    _mig = _RM.maybe_auto(HERE, flag='ROLE_SCOPE_MIGRATE')
    if _mig.get('ok') and not _mig.get('skipped'):
        log('★ 角色作用域迁移完成：account=%s，backup=%s'
            % (_mig.get('accountId'), _mig.get('backup')))
    elif _mig.get('error'):
        log('★ 角色作用域迁移失败（继续旧路径）：%s' % _mig.get('error'))
except Exception as _me:                       # noqa: BLE001
    log('角色作用域迁移异常（继续旧路径）：%s' % _me)


def _norm_homeland(hl):
    """★ 把 `Homeland` 整成**客户端自己认的形状**。

    ★★ 2026-10-01 找到的关键 bug（老板："管家根本不认识我 / 这不像我的家园 / 家园事务空白"）：
      客户端 `Homeland.fq` **是一张表(dict)**，不是数组：
        · `FangQiModel.lua:64-88`   `fq.mid = tonumber(data.mid)` / `fq.fqId = ...` /
                                    `fq.dpId` / `fq.type = "房契"` / `fq.id = "fq100"`
        · `Role:getHouseId()`（`Role.lua:4711`）  `return fq.mid`
        · `BaseMap:isUserMap()`（`BaseMap.lua:4262`）
              `tonumber(self.mid) == tonumber(fq.mid)`
      而玩家存档里是 `fq = [ {fqId=..., mid=640, ...} ]`（数组）⇒ `fq.mid` 取到 **nil**
      ⇒ `isUserMap()` 恒为 false ⇒ `GuanJiaModule:entryMap`（:624）里的
      `createInitialGuanJia` 不执行 ⇒ **管家那排按钮一个都不出现**。
      这里把数组形态合并成一张表（元素里的字段摊平上来），并补齐她代码要读的字段。
    """
    if not isinstance(hl, dict):
        return hl
    fq = hl.get('fq')
    merged = {}
    if isinstance(fq, dict):
        # 混合形态：表里还留着老数组元素（数字键 "1"/"2"…）⇒ 先摊平，再让顶层字段覆盖
        for k in list(fq.keys()):
            if str(k).isdigit():
                v = fq.pop(k)
                if isinstance(v, dict):
                    for kk, vv in v.items():
                        merged.setdefault(kk, vv)
        for kk, vv in fq.items():
            merged[kk] = vv
    elif isinstance(fq, list):
        for it in fq:
            if isinstance(it, dict):
                merged.update(it)
    hl['fq'] = fq = merged
    if not isinstance(fq, dict) or not fq:
        return hl
    fq.setdefault('id', 'fq100')            # `FangQiModel` 写的就是这个
    fq.setdefault('type', '房契')
    fq.setdefault('name', '家园')
    # `Role:getHouseStatus()` 读 `fq.status`：1 = 已搬入（我们私家服天生就算搬进去了）
    if not fq.get('status'):
        fq['status'] = 1
    # `Role:getDpId()` 读 `fq.dpId`，`HomelandRoomUtil:outDoorByDp` 要用
    if not fq.get('dpId'):
        try:
            import fz_homeland_map as _hm
            fq['dpId'] = _hm._pick_dp(str(fq.get('fqId') or '')) or str(fq.get('fqId') or '')
        except Exception:                                             # noqa: BLE001
            fq['dpId'] = str(fq.get('fqId') or '')
    if not isinstance(hl.get('roomnum'), int) or hl.get('roomnum') in (0, None):
        try:
            import fz_homeland_map as _hm
            tpl = _hm.find_fq(str(fq.get('fqId') or '')) or {}
            hl['roomnum'] = int(tpl.get('roomnum') or 0) or hl.get('roomnum') or 0
        except Exception:                                             # noqa: BLE001
            pass
    # ★★ 2026-10-21（田圃"种下去、重登就没了"的真根因）：
    #   客户端把种植数据存在 `Homeland.plant`，且是**按土地 id 作键的表**——
    #   `SeedModel:seed` 里 `rolePlantInfo[land.id] = {...}`（`land.id` 形如 `f_1`）
    #   再 `setHomelandAttr("plant", rolePlantInfo)`（`SeedModel.lua:72-93`）。
    #   字符串键的 Lua 表序列化成 JSON **object**，而这里原来写的是
    #   `if not isinstance(hl.get(k), list): hl[k] = []` ⇒ 一登录就把 dict 抹成 `[]`
    #   ⇒ 玩家种下的作物**全部消失**（`dinner`/`dq`/`yq` 同理，客户端都用 `pairs` 读）。
    #   现在只对**缺失或根本不是表**的才补默认值，绝不覆盖客户端真数据。
    for k in ('dq', 'yq', 'plant', 'dinner'):
        if not isinstance(hl.get(k), (list, dict)):
            hl[k] = {}
    for k, dv in (('prIdIndex', 0), ('prnum', 0)):
        if not isinstance(hl.get(k), int):
            hl[k] = dv
    return hl


def _norm_meridian(role):
    """★ 把 `meridian` 整成客户端敢吃的结构。

    ★★ 2026-10-01：老版本的服务端通脉丹往这里写过 `activated / chartId / buffs / attached`
      ——**客户端不认这些**。而 `Meridian:initMerdian()`（`Meridian.lua:74`）是
      "`meridian` 为空才初始化"，被写歪以后**表非空 ⇒ 跳过初始化**
      ⇒ `meridian.meridianCount` 是 nil ⇒ 经脉面板 `nil + 1` 报错（"点了没效果"的真身）。
      这里补齐客户端真正要读的键（缺失才补，不动玩家真实进度）。
    """
    if not isinstance(role, dict):
        return role
    m = role.get('meridian')
    if not isinstance(m, dict):
        m = {}
    changed = []
    for k in ('activated', 'attached', 'buffs', 'chartId'):
        if k in m:
            m.pop(k, None)
            changed.append('-' + k)
    for k, dv in (('meridianCount', 0), ('acupointCount', 0), ('acupointState', 1),
                  ('alreadyDisease', 0), ('alreadyDisorder', 0), ('failCount', 0)):
        if not isinstance(m.get(k), (int, float)):
            m[k] = dv
            changed.append(k)
    if not isinstance(m.get('attrList'), list):
        m['attrList'] = []
        changed.append('attrList')
    if not isinstance(m.get('attrTotal'), dict):
        m['attrTotal'] = {k: 0 for k in ('qiMax', 'neiLiLimit', 'atk',
                                         'dodge', 'def', 'damage', 'protect')}
        changed.append('attrTotal')
    if changed:
        log('★ 经脉结构修复：%s（meridianCount=%s）' % (','.join(changed), m.get('meridianCount')))
    # 玄络印记页：`MeridianRoleSystemImpl:__init`（:50-55）要求 mPageList 至少一页，否则直接 error
    im = role.get('m_meridianImprintings')
    if isinstance(im, dict):
        import fz_api.meridian as _meridian
        clean = _meridian._impr_clean(im)
        if clean is None:
            # 页表损坏时保留仍在 map 中的印记，确保客户端能加载。
            mp = im.get('mImprintingMap')
            mp = mp if isinstance(mp, dict) else {}
            im['mPageList'] = {'1': list(mp)}
            im['mImprintingMap'] = mp
            im['mCurrPage'] = 1
        else:
            role['m_meridianImprintings'] = clean
    return role


def _sync_imprint_mirror(role, where='下发'):
    """经脉天赋镜像对账（下发/回退路径共用）。失败只记日志，绝不影响下发。"""
    if not isinstance(role, dict):
        return role
    try:
        import fz_api.meridian as _MRm
        _act, _why = _MRm.note_imprintings(_MRm.MirrorCtx(HERE), role)
        if _act == 'restored':
            log('★ %s：经脉天赋为空，已用服务端镜像补回（%s）' % (where, _why))
        elif _act == 'updated':
            log('★ %s：经脉天赋镜像已刷新' % where)
    except Exception as _me:                        # noqa: BLE001
        log('%s：经脉天赋镜像对账失败（按原档）：%s' % (where, _me))
    return role


def _overlay_persisted_attrs(role):
    """把客户端上传存档里的**先天属性 / 福缘**盖到角色档上再下发。

    为什么要：先天属性丹/福源丹是**客户端本地**生效的（跟其它测试礼包一样），
    改完的值随存档上传到 saves/。但 `--role ours` 每次下发的是 roles/full.json，
    不盖一下的话重新登录就被打回原样（先天 200/福缘 86）。
    只盖这 5 个字段 + 先天分配方案，别的一概不动 —— full.json 里"功能全开"的部分不能丢。
    """
    try:
        p = _canonical_save_path()
        if not os.path.exists(p):
            return role
        with open(p, 'r', encoding='utf-8') as f:
            j = json.load(f)
        src = (j[0] if isinstance(j, list) and j else j)
        if not isinstance(src, dict):
            return role
        got = {}
        for k in ('str', 'int', 'con', 'dex', 'luck'):
            v = src.get(k)
            if isinstance(v, (int, float)) and not isinstance(v, bool):
                got[k] = v
        if got:
            role.update(got)
            log('★ 先天属性/福缘回写（来自客户端存档）：%s' % got)
        sp = src.get('naturalAttrPlan')
        if isinstance(sp, dict) and isinstance(role.get('naturalAttrPlan'), dict):
            sd = (sp.get('planDict') or {}).get('base')
            if isinstance(sd, dict):
                role['naturalAttrPlan'].setdefault('planDict', {})['base'] = sd
        # ★★ 2026-10-01 老板要「经脉丹（服务端生效）」：经脉 / 奇经 / 天赋这些**存档字段**
        #   以前不下发 ⇒ 服务端改了客户端也看不到（两本账）。这里一并盖上去
        #   （只搬这几个键，full.json 里"功能全开"的部分仍然不动）。
        # ★ 2026-10-01 老板：'买了房子，退出重进就没了' —— 房契/地契字段不在回写名单里，
        #   登录时客户端拿到 roles/full.json（没房子）⇒ 本地房契被覆盖 ⇒ 再上传就真丢。
        # ★ 客户端真正存房子的是 `Homeland`（大写，里面才有 fq/dq/roomnum）
        for k in ('Homeland', 'fq', 'dpId', 'location', 'houseName', 'homelandAttr', 'homeLandRoleData',
                  'homeland', 'meridian', 'hiddenMeridianData', 'm_meridianImprintings',
                  'PrepareTalent', 'DreamTalent', 'meridianExp', 'meridianTalent',
                  # ★ 2026-10-01 两颗冲脉丹的**永久标记**（必须随角色下发，否则重登就失效）
                  'fzBreak100', 'fzHiddenBreak100',
                  # ★ 2026-10-04 疲倦值随存档回写（安神枕 +500 是客户端本地加的，
                  #   不回写的话重登就被服务端模板打回）
                  'pijuan',
                  # ★ 2026-10-05 神兵领取修复：shenBingItems（神兵列表，含打造完未领取的）
                  #   不回写的话客户重登（特别版网络不稳易触发）⇒ 下载把未领取神兵清空
                  #   ⇒ 命名确定后 addItemCount(weapon_N) 查不到 ⇒ 静默领取失败
                  'shenBingItems',
                  # ★ 2026-10-05 锻造材料同理：冶炼箱（smeltBox）/药囊（medicinalBox）里的
                  #   矿石/药材不回写 ⇒ 重登清空 ⇒ 锻造炉材料选择器显示不出材料
                  'smeltBox', 'medicinalBox',
                  # ★ 2026-10-06 锻造知识同理：书匣（literaryBox，锻造图谱的研读等级）
                  #   不回写 ⇒ 重登图谱消失 ⇒ "尚未学习对应技艺，无法锻造材料"
                  'literaryBox',
                  # ★ 2026-10-06 背包神兵可携带上限（老板定 99）：不回写的话客户端改了
                  #   （升级购买/直接置数）重登就被 full.json 模板打回 1 ⇒ 领取又被拦
                  'bagShenBingNumLimit',
                  # ★ 2026-10-06 拥有神兵上限（老板定 99，同上）
                  'shenBingNumLimit'):
            v = src.get(k)
            if v is not None:
                role[k] = v
        # 模板的印记不属于当前角色；旧档缺少新字段时交给客户端转换旧字段。
        if src.get('m_meridianImprintings') is None:
            role.pop('m_meridianImprintings', None)
        if 'meridianImprinting' in src:
            role['meridianImprinting'] = src['meridianImprinting']
        else:
            role.pop('meridianImprinting', None)
        # ★★ 2026-10-06 老板定：背包/拥有神兵上限**登录保底 99**。
        # ★ 2026-10-26 老板：「提高神兵持有上限（最高到 500）」——保底不变，
        #   但存档里更高的值（GM 面板设的 100..500）必须保留，最高夹到 500。
        #   老档新档一律至少 99；已经设到 500 的号重登不会被 99 打回。
        for _k_limit in ('bagShenBingNumLimit', 'shenBingNumLimit'):
            try:
                _v_limit = int(float(role.get(_k_limit) or 0))
            except (TypeError, ValueError):
                _v_limit = 0
            role[_k_limit] = max(99, min(_v_limit, 500))
        # ★★ 2026-10-04 老板：疲倦值**登录保底 500**——入梦门槛 ≥80、入梦一次 -80。
        #   客户实测"用了安神枕疲倦值上去了、重登又被打回 41"⇒ 服务端兜底，
        #   每次登录至少给 500（够入梦 6 次）；存档里更高的照常保留。
        if not isinstance(role.get('pijuan'), (int, float)) or isinstance(role.get('pijuan'), bool) \
                or role.get('pijuan', 0) < 500:
            role['pijuan'] = 500
            log('★ 疲倦值保底 500（入梦门槛 ≥80，入梦一次 -80）')
        # ★★ 2026-10-04 玩家反馈「没有药囊/百毒谱打不开 → 神兵任务卡住」：
        #   背包的药囊页签(medicinalBox)只在 getInheritFlag("毒药系统")>=1 时创建
        #   （MapBag.lua:144），而这个标记官方只有学了门派毒术技能才开
        #   （PoisonUtil:openPoisonSysFromSkill 置 2）⇒ 普通玩家永远没有药囊。
        #   服务端登录时在 _inherit_flags（存档键[21]，Role_Inherit.lua）里保底置 2。
        _iflags = role.get('_inherit_flags')
        if not isinstance(_iflags, dict):
            _iflags = {}
            role['_inherit_flags'] = _iflags
        try:
            _poison = int(_iflags.get('毒药系统') or 0)
        except (TypeError, ValueError):
            _poison = 0
        if _poison < 2:
            _iflags['毒药系统'] = 2
            log('★ 毒药系统标记保底置 2（药囊页签可见，MapBag.lua:144 门槛）')
        # ★★ 2026-10-05 老板实测"我没通过神兵系列任务，不能打造"：神兵系统（锻造/强化/领取）
        #   整体被「唐门之乱」剧情锁着（开始神兵任务=2 才开；=1 还在送贺礼阶段）。
        #   单机版直接保底置 2 —— 免做长剧情，锻造炉/神兵主界面/领取全部解锁。
        try:
            _sbq = int(_iflags.get('开始神兵任务') or 0)
        except (TypeError, ValueError):
            _sbq = 0
        if _sbq < 2:
            _iflags['开始神兵任务'] = 2
            log('★ 开始神兵任务标记保底置 2（神兵系统解锁，免做唐门之乱剧情）')
        # ★★ 2026-10-01：`Homeland.fq` 必须是表(dict)，不是数组 ——
        #   否则客户端 `BaseMap:isUserMap()` 拿到 `fq.mid = nil` ⇒ 管家不认人。
        if isinstance(role.get('Homeland'), dict):
            _norm_homeland(role['Homeland'])
            _fq1 = role['Homeland'].get('fq')
            if isinstance(_fq1, dict):
                log('★ 家园房契下发：fqId=%s mid=%s dpId=%s status=%s roomnum=%s'
                    % (_fq1.get('fqId'), _fq1.get('mid'), _fq1.get('dpId'),
                       _fq1.get('status'), role['Homeland'].get('roomnum')))
        # ★★ 2026-10-03 老板：**关卡全解锁** —— 客户在 itype=5 的旧版本上买过卷，
        #   解锁标记（m_volume）当时从没写进存档；新版只在"再次购买"时才写。
        #   直接在角色下发时把 m_volume 设成 volume_1..8 全开（客户端收到后随存档
        #   持久化，旧档照用），不再依赖"重新买一遍"。
        role['m_volume'] = {'volume_%d' % i: True for i in range(1, 9)}
        log('★ 关卡全解锁：m_volume volume_1..8 = true（随角色下发）')
        # ★ 经脉 / 玄络印记：修掉老版本写歪的结构（否则经脉面板会报错、丹药"没效果"）
        _sync_imprint_mirror(role)
        _norm_meridian(role)
        log('★ 经脉/天赋字段随存档回写：%s'
            % [k for k in ('meridian', 'hiddenMeridianData', 'PrepareTalent', 'DreamTalent')
               if k in src])
    except Exception as e:
        log('先天属性回写失败（忽略，照原样下发）: %s' % e)
    return role


def _force_offline_pvp(role):
    """★ P1-4（M2 复核 F6；**已按客户端源码纠正 M2 计划的两处错误**）：
    把角色钉成「离线模式」，阻止客户端在 TCP 层拨号官方区服。

    纠正依据（客户端 Lua 实测）：
      ① M2 计划说改 `DataBase` 键 `MapPvp` —— 但 `DataBase:setDataByString` 走的是
         `cc.UserDefault`（`DataBase.lua:144-154`），即**客户端本地 SharedPreferences**，
         服务端**根本改不到**；且它的值域是 `"ONLINE"`/`"OFFLINE"` 英文，
         不是计划里写的 `"离线模式"`。
      ② 真正能拦住的、且在**角色存档里**的门控是 `BaseMap.lua:1103`：
             `User:getRole():getFlag("PVP战斗状态") ~= "离线模式"`
          ⇒ 只要 `_flags["PVP战斗状态"] = "离线模式"`，`__connectWeb()` 就不会被调用。
      ③ 否则 `FubenClient.lua:47/:833` 会硬编码拨号 `119.23.215.99:9529`（官方区服）。
    `_flags` 里同类项都是中文字面量（"空闲中"/"离开副本"），故用 "离线模式"。
    """
    if not isinstance(role, dict):
        return role
    fl = role.get('_flags')
    if not isinstance(fl, dict):
        fl = {}
        role['_flags'] = fl
    if fl.get('PVP战斗状态') != '离线模式':
        fl['PVP战斗状态'] = '离线模式'
    return role


def save_download(headers):
    import fz_api.save_transfer as _st
    import fz_api.wallet as _wallet
    with _st._LOCK, _wallet._wallet_lock(headers):
        return _save_download_locked(headers)


def _attach_import_receipt(role):
    import fz_api.save_transfer as _st
    pending, _ = _st.pending_active(HERE)
    if pending:
        role['m_fzImportReceipt'] = _st.pending_receipt(HERE)


def _save_download_locked(headers):
    """`download_user_file_2`

    契约（`StartGameLayer.lua:172-224`）：`errcode==0` 时它把 `data` 当**密文**再解一层，
    解出来必须是 JSON **数组**、`[1]` 是角色存档；`errcode!=0` 则置 `isReset="Y"` 去建号。

    ★ `--role ours` 时下发**我们自己的角色档**（`work/roles/full.json`，功能全开）：
      这样客户端读到的是我们的角色，主界面功能区按她的条件全部显示。
    """
    # ★★ 2026-10-04 传承闭环（E2E 实测补上的最后一环）★★
    #   传承成功（finishNextRoleTask）后，原版语义 = 账号的存档被换成**继承人档**，
    #   重启后玩家接档继续玩。以前这里只把继承人档存在 inherit_skin_state 的 nextRole
    #   里、建号下发时仍然给老档 ⇒ 重启后变成种子号（老板实测："传承人叫噜噜，但是
    #   这个不是"）。现在：download 时若 nextRole 有继承人档 ⇒ **一次性下发**（带
    #   inheritCount 计次、身份隔离），发完即清。
    try:
        # ★ 2026-10-27：inherit_skin_state 是**账号级**文件，迁移后在 data/users/<account>/。
        try:
            import fz_api.identity as _IDN
            _st_p = os.path.join(_IDN.account_dir(), 'inherit_skin_state.json')
        except Exception:                          # noqa: BLE001
            _st_p = ''
        if not _st_p or not os.path.exists(_st_p):
            _st_p = _scoped_path('inherit_skin_state.json')
        if os.path.exists(_st_p):
            with open(_st_p, encoding='utf-8') as _f:
                _st = json.load(_f)
            # The account record only owns skins; inheritance and pending
            # downloads belong to the active role, not another slot.
            import fz_api.identity as _IDN2
            if _IDN2.is_migrated(None):
                # Upgrade a pending legacy handoff before choosing the role.
                import fz_api.inherit_skin as _inherit_skin
                if _inherit_skin._ensure_role_players(None, _st):
                    _IDN2.write_json_atomic(_st_p, _st)
                _pl = _st.get('rolePlayers') or {}
                _pk = _IDN2.active_role_id()
            else:
                _pl = _st.get('players') or {}
                # players 的键是账号键；只有唯一一条时才允许兜底，避免多账号
                # 老账本里取到别人的 nextRole。
                _pk = str(_IDN2.account_id() or '')
                if _pk not in _pl:
                    _pk = str(_IDN2.active_userid() or '')
                if _pk not in _pl:
                    _pk = next(iter(_pl)) if len(_pl) == 1 else None
            _nr = (_pl.get(_pk) or {}).get('nextRole') if _pk else None
            _heir = None
            if isinstance(_nr, dict):
                _rd = _nr.get('roleData')
                if isinstance(_rd, list) and _rd and isinstance(_rd[0], dict):
                    _heir = dict(_rd[0])     # 客户端上行 roleData={roleData} 多包的一层
                elif isinstance(_rd, dict):
                    _heir = dict(_rd)
            if _heir is not None:
                _cnt = int(_pl.get(_pk, {}).get('inheritCount') or 1)
                # ★ 2026-10-21：用玩家在「起名」那一步输入的名字覆盖默认的「继承者」。
                #   客户端的 roleData 里名字是默认值，真正的名字只存在服务端账本里。
                _hn = str((_pl.get(_pk) or {}).get('heirName') or '').strip()
                if _hn:
                    _heir['name'] = _hn
                _heir['inheritCount'] = _cnt            # 计次回填（700/800...级门槛与历代前辈都读它）
                # ★ 2026-10-27：继承人用自己的 userid（createNextRoleTask 分配），
                #   不再强写成常量；否则存档位/ArchiveLayer 与实际角色对不上。
                try:
                    _hu = int(_heir.get('userid') or 0)
                except (TypeError, ValueError):
                    _hu = 0
                if not _hu:
                    try:
                        _hu = int(((_pl.get(_pk) or {}).get('heir') or {}).get('userid') or 0)
                    except (TypeError, ValueError):
                        _hu = 0
                if not _hu:
                    try:
                        import fz_api.identity as _ID5
                        _hu = int(_ID5.active_userid() or 0)
                    except Exception:                  # noqa: BLE001
                        _hu = 0
                _heir['userid'] = _hu or PRIVATE_USERID
                _heir['accountId'] = _heir['userid']
                _force_offline_pvp(_heir)                 # ★ P1-4：继承档同样钉死离线
                # ★★ 2026-10-21（端到端演练发现）：**继承档也要关卡全解锁**。
                #   普通下发那条路（下面 `_j[0]['m_volume'] = ...`）有这一段，
                #   接档这条路**漏了** ⇒ 传承之后新角色一上来关卡又全锁上，
                #   和"继承来的角色"的预期完全不符。
                _heir['m_volume'] = {'volume_%d' % _i: True for _i in range(1, 9)}
                # ★ 2026-11-25（传承后重启「无法连接网络」）：接档是客户端**唯一**
                #   会吃整份角色的下载路径，必须和普通下发同口径净化。
                #   钱包/存档里的 NaN/inf 曾让下面的 `int()` 抛异常，旧代码直接
                #   `errcode=1`，客户端把它当“无存档”去建号 ⇒ 传承后进不去。
                try:
                    import fz_api.role_data as _rdp
                    _heir, _heir_fixed = _rdp.sanitize_numbers(_heir)
                    if _heir_fixed:
                        log('★ 传承接档：下发前净化 %d 个非有限/超上限数值' % _heir_fixed)
                except Exception as _san_e:             # noqa: BLE001
                    log('传承接档净化失败（按原值继续）：%s' % _san_e)
                # ★ 2026-10-21：继承档也是角色档，货币必须按**唯一钱包**投影；
                #   否则接档后显示的是客户端本地的旧数字（和服务器对不上）。
                #   ★ 2026-11-25：投影失败**不能**回 errcode!=0 —— 客户端会把它当
                #   “无存档”并走建号，反而丢掉传承接档。普通下载路径一直是这么做的。
                try:
                    import fz_api.role_data as _rdp
                    _rdp.project_wallet(_heir, headers, issue_baseline=True)
                except Exception as _pe:              # noqa: BLE001
                    log('继承档钱包投影失败（按存档原值继续下发）：%s' % _pe)
                try:
                    import fz_api.role_data as _rdp2
                    _rdp2.project_inherit(_heir)
                    _rdp2.project_privileges(_heir, headers)
                except Exception as _pe2:             # noqa: BLE001
                    log('继承档传承/特权投影失败（按存档原值继续下发）：%s' % _pe2)
                # ★ 2026-11-25 复查：project_wallet 是在上面的净化之后才注入
                #   钱包值的；钱包值若超上限（1e13/10^30），这里必须再净化一次，
                #   否则响应会重新超限，和 _save_write_atomic 的落盘结果分叉。
                try:
                    import fz_api.role_data as _rdh2
                    _heir, _heir_fixed2 = _rdh2.sanitize_numbers(_heir)
                    if _heir_fixed2:
                        log('★ 传承接档：投影后二次净化 %d 个值' % _heir_fixed2)
                except Exception as _ph2:              # noqa: BLE001
                    log('传承接档投影后二次净化失败（按原值继续）：%s' % _ph2)
                _pl[_pk]['nextRole'] = None   # 一次性，发完即清
                # ★ 名字是一次性的：用完就清，否则下一次没取名的继承人会被套上旧名字
                _pl[_pk].pop('heirName', None)
                # ★★ 2026-10-21：改**原子写** —— 这里原来是直接 open('w') 写活账本，
                #   而此刻客户端正在 Game:restart()（紧接着就来读这份账），
                #   半截 JSON 会让接档下发整个走异常分支（回退成旧角色）。
                try:
                    import fz_api.role_data as _rdw
                    _rdw.write_json_atomic(_st_p, _st)
                except Exception:                       # noqa: BLE001
                    with open(_st_p, 'w', encoding='utf-8') as _f:
                        json.dump(_st, _f, ensure_ascii=False)
                _second = {}
                try:
                    if isinstance(_nr, dict) and isinstance(_nr.get('roleSecond'), dict):
                        _second = dict(_nr['roleSecond'])
                except Exception:                   # noqa: BLE001
                    _second = {}
                try:                                    # 老存档第二个元素（jingMaxRecord 等）原样带上
                    _sp2 = _canonical_save_path()
                    try:
                        # 传承后 active 已是新 role；第二元素在**前世**的档里，
                        # 从新 role meta 的 fromRoleId 找回（2026-10-27）。
                        import fz_api.identity as _IDS
                        _mp = _IDS.role_meta_path(None)
                        if os.path.isfile(_mp):
                            with open(_mp, encoding='utf-8') as _mf:
                                _from = (json.load(_mf) or {}).get('fromRoleId')
                            if _from:
                                _sp2 = _IDS.role_save_path(None, _from)
                    except Exception:                   # noqa: BLE001
                        pass
                    with open(_sp2, encoding='utf-8') as _f:
                        _old = json.load(_f)
                    if isinstance(_old, list) and len(_old) > 1 and isinstance(_old[1], dict):
                        if not _second:
                            _second = _old[1]
                except Exception:
                    pass
                _attach_import_receipt(_heir)
                # ★ 2026-11-25：第二个元素（jingMaxRecord 等）也来自旧档，同样净化。
                #   客户端全局 `json` 是 JSON4Lua：`decode_scanNumber` 只接受
                #   `+-0123456789.eE`，裸 `Infinity/NaN` 会让 `json.decode`
                #   返回 nil（角色丢失/后续回调异常），所以下发必须是标准 JSON。
                try:
                    import fz_api.role_data as _rds
                    _second, _sec_fixed = _rds.sanitize_numbers(_second)
                    if _sec_fixed:
                        log('★ 传承接档：第二元素净化 %d 个非有限/超上限数值' % _sec_fixed)
                except Exception as _se:                # noqa: BLE001
                    log('传承接档第二元素净化失败（按原值继续）：%s' % _se)
                _arr_text = json.dumps([_heir, _second], ensure_ascii=False,
                                       allow_nan=False)
                # ★ 2026-10-27：继承人档立即落到**新 role** 的 save，
                #   即使客户端随后上传失败，也不会回退成前世角色。
                try:
                    import fz_api.identity as _IDW
                    _saved_text = _save_write_atomic(
                        _IDW.role_save_path(), _arr_text)
                    if isinstance(_saved_text, str):
                        _arr_text = _saved_text
                    log('★ 传承接档：继承人档已落盘 saves/%s.json'
                        % _IDW.active_role_id())
                except Exception as _we:                # noqa: BLE001
                    log('传承接档落盘失败（仅下发）：%s' % _we)
                _arr = _arr_text.encode('utf-8')
                fzc.KNOWN[b'FZJH03'] = {'key': SESSION['key'], 'iv': b'PcIQIZifRalhZ88n'}
                log('★ 传承接档：下发继承人《%s》(sex=%s, inheritCount=%s)，nextRole 已清'
                    % (_heir.get('name'), _heir.get('sex'), _cnt))
                return {'errcode': 0, 'data': fzc.encrypt(_arr, b'FZJH03').decode('ascii'),
                        'rand_t': time.time()}
    except Exception as _e:
        log('传承接档下发失败（按原流程走）：%s' % _e)

    if ROLE_MODE == 'ours':
        p = os.path.join(ROLE_DIR, 'full.json')
        _save_role = None
        # ★★ 2026-10-01 关键修复：「玩了一会重启就没了」= 我们只发模板、没发玩家存档。
        #   现在：**存档为准**（进度是玩家的），模板只**补缺失的键**（功能全开的开关来自模板）。
        try:
            # ★★ 2026-10-01：读**本机唯一存档位**（与 `save_upload` 同一个文件）。
            _sp = _canonical_save_path()
            if not os.path.exists(_sp):
                # ★ 2026-10-27：迁移后**禁止**回退到按请求头算出来的旧档，
                #   否则切到空位/新角色会读到另一个角色的历史档。
                _legacy_ok = True
                try:
                    import fz_api.identity as _IDM
                    _legacy_ok = not _IDM.is_migrated(None)
                except Exception:                      # noqa: BLE001
                    pass
                if _legacy_ok:
                    _uuid = headers.get('uuid') or 'nouuid'
                    _uid = headers.get('userid') or '0'
                    _alt = os.path.join(SAVE_DIR, hashlib.md5(
                        ('%s|%s' % (_uuid, _uid)).encode()).hexdigest()[:16] + '.json')
                    if os.path.exists(_alt):
                        _sp = _alt
            if os.path.exists(_sp) or os.path.exists(_sp + '.lastgood'):
                _save_role, _used = _load_role_save_with_fallback(_sp)
                if isinstance(_save_role, dict):
                    log('★ 下发角色：以玩家存档为准（%s，%d 个键）'
                        % (os.path.basename(_used or _sp), len(_save_role)))
        except Exception as _e:                                       # noqa: BLE001
            log('读玩家存档失败（退回纯模板）：%s' % _e)
        # ★ 2026-10-27：迁移后 active 角色没有存档（空位/刚建号待上传）时，
        #   不能再下发 roles/full.json 模板，否则客户端会拿到一个“别人的角色”。
        try:
            import fz_api.identity as _IDO
            if _IDO.is_migrated(None) and _save_role is None:
                log('★ active role 无存档（空位/待上传），拒绝下发模板')
                return {'errcode': 1, 'errmsg': 'no save', 'rand_t': time.time()}
        except Exception:                                          # noqa: BLE001
            pass
        if os.path.exists(p):
            with open(p, 'r', encoding='utf-8') as f:
                role = json.load(f)
            if isinstance(_save_role, dict):
                _saved_keys = len(_save_role)
                _new = dict(role)
                _new.update(_save_role)        # 存档优先；模板里的键存档没有的仍保留
                role = _new
                log('★ 合并完成：模板 + 玩家存档（存档 %d 键，合并后 %d 键）'
                    % (_saved_keys, len(role)))
            try:
                import fz_api.role_data as _rdn
                role, _nf = _rdn.sanitize_numbers(role)
                if _nf:
                    log('★ 下发前净化 %d 个非有限/超上限数值' % _nf)
            except Exception:                          # noqa: BLE001
                pass
            # ★ 2026-10-27：**不再**把 userid 强写成常量。
            #   角色档 / 存档位 / 下发三者必须是同一个值，否则 ArchiveLayer
            #   会把当前位显示成“未使用”，点击走 reset 清档。
            try:
                import fz_api.identity as _ID4
                _au = _ID4.active_userid()
                if _au > 0:
                    if role.get('userid') not in (None, _au):
                        log('★ 下发：角色 userid %s 跟随 active=%s'
                            % (role.get('userid'), _au))
                    role['userid'] = _au
                elif role.get('userid'):
                    _ID4.set_active(userid=int(role['userid']))
                role['accountId'] = role.get('userid') or PRIVATE_USERID
            except Exception as _e:                    # noqa: BLE001
                log('下发 userid 同步失败（按原档）：%s' % _e)
            role = _force_offline_pvp(role)          # ★ P1-4：钉死离线，不拨号官方区服
            role = _overlay_persisted_attrs(role)
            role = _apply_storage_ck(role)            # ★ 2026-10-26：储物箱容量
            try:
                import fz_api.role_data as _rd
                _rd.project_wallet(role, headers, issue_baseline=True)
            except Exception as _pe:
                # ★ 投影失败绝不能回 errcode=1（客户端会把任何非 0 当成「无存档」，
                #   走到建号界面并可能清空当前角色）。按存档原值继续下发即可。
                log('钱包投影失败，按存档原值继续下发：%s' % _pe)
            _attach_import_receipt(role)
            # ★ 2026-11-25 复查：_overlay_persisted_attrs 会从原始存档再拷字段，
            #   且 project_wallet 在此之后注入；下发前必须再净化一次 + 严格编码，
            #   否则 --role ours 仍可能把 NaN/Infinity 发给客户端。
            try:
                import fz_api.role_data as _rdz
                role, _rz = _rdz.sanitize_numbers(role)
                if _rz:
                    log('★ 下发前二次净化 %d 个非有限/超上限数值' % _rz)
            except Exception as _rz_err:               # noqa: BLE001
                log('下发前二次净化失败（按原值继续）：%s' % _rz_err)
            arr = json.dumps([role], ensure_ascii=False,
                             allow_nan=False).encode('utf-8')
            fzc.KNOWN[b'FZJH03'] = {'key': SESSION['key'], 'iv': b'PcIQIZifRalhZ88n'}
            log('★ 下发我们自己的角色档 roles/full.json（lv=%s）' % role.get('lv'))
            return {'errcode': 0, 'data': fzc.encrypt(arr, b'FZJH03').decode('ascii'),
                    'rand_t': time.time()}
        log('★ --role ours 但找不到 roles/full.json，回退到客户端上传的存档')

    # ★★ 2026-10-21（统一角色账）：**规范档优先**。
    #   原来这里按 `md5(请求头 uuid|userid)` 算文件名 —— 客户端 uuid 是另一串
    #   （`guanfang0d35…`），算出来正好是**旧存档位** `saves/ceb5941f…`（lv=38）。
    #   也就是说：只要客户端走一次"全新下载"，就会拿到 38 级的旧档，
    #   而不是 462 级的活档 —— 老板说的「服务器读取不同版本数据」。
    #   现在先找规范档；只有它不存在时才退回旧算法（兼容老部署）。
    p = _canonical_save_path()
    key = _canonical_save_key()
    if not os.path.exists(p):
        # ★ 2026-10-27：迁移后空位/待上传位直接回 no save，不再按请求头猜旧档。
        _legacy_ok = True
        try:
            import fz_api.identity as _IDM2
            _legacy_ok = not _IDM2.is_migrated(None)
        except Exception:                          # noqa: BLE001
            pass
        if _legacy_ok:
            uuid = headers.get('uuid') or 'nouuid'
            userid = headers.get('userid') or '0'
            key = hashlib.md5(('%s|%s' % (uuid, userid)).encode()).hexdigest()[:16]
            p = os.path.join(SAVE_DIR, key + '.json')
    if not os.path.exists(p):
        return {'errcode': 1, 'errmsg': 'no save', 'rand_t': time.time()}
    try:
        with open(p, 'r', encoding='utf-8') as f:
            plain = f.read().encode('utf-8')
    except Exception as _read_e:                       # noqa: BLE001
        _lg_role, _lg_used = _load_role_save_with_fallback(p)
        if not isinstance(_lg_role, dict):
            log('角色下发失败（活档不可读）：%s' % _read_e)
            return {'errcode': 1, 'errmsg': 'no save', 'rand_t': time.time()}
        plain = json.dumps([_lg_role], ensure_ascii=False,
                           allow_nan=False).encode('utf-8')
        log('★ 下载：活档读取失败，已回退 %s'
            % os.path.basename(_lg_used or (p + '.lastgood')))
    # ★★ 2026-10-03 单机版走的就是这条回退路（--danji 净化掉了 roles/full.json，
    #   `--role ours` 找不到模板 ⇒ 直接回客户端自己上传的存档）——
    #   所以「关卡全解锁」必须**也**在这条路上注入，否则单机版永远不生效：
    #   解出存档（数组 [role] 或对象都兼容）→ m_volume 全开 → 按原形状回写。
    _j = None
    try:
        _j = json.loads(plain)
        import fz_api.role_data as _rd
        # ★ 2026-11-25：旧档里的 NaN/inf 不能让回退路径再吐给客户端。
        _j, _jfixed = _rd.sanitize_numbers(_j)
        if _jfixed:
            log('★ 回退下发：净化 %d 个非有限/超上限数值' % _jfixed)
        if isinstance(_j, list) and _j and isinstance(_j[0], dict):
            _j[0]['m_volume'] = {'volume_%d' % i: True for i in range(1, 9)}
            _force_offline_pvp(_j[0])                     # ★ P1-4：回退路径同样钉死离线
            _rd.project_wallet(_j[0], headers, issue_baseline=True)
            _rd.project_inherit(_j[0])
            _rd.project_privileges(_j[0], headers)
            _sync_imprint_mirror(_j[0], '回退下发')
            _norm_meridian(_j[0])
            _attach_import_receipt(_j[0])
            _j, _jz = _rd.sanitize_numbers(_j)
            if _jz:
                log('★ 回退下发：投影后二次净化 %d 个值' % _jz)
            plain = json.dumps(_j, ensure_ascii=False, allow_nan=False).encode('utf-8')
            log('★ 关卡全解锁（回退路径）：m_volume volume_1..8 = true；PVP 已钉离线；货币已按钱包投影')
        elif isinstance(_j, dict):
            _j['m_volume'] = {'volume_%d' % i: True for i in range(1, 9)}
            _force_offline_pvp(_j)                        # ★ P1-4：回退路径同样钉死离线
            _rd.project_wallet(_j, headers, issue_baseline=True)
            _rd.project_inherit(_j)
            _rd.project_privileges(_j, headers)
            _sync_imprint_mirror(_j, '回退下发')
            _norm_meridian(_j)
            _attach_import_receipt(_j)
            _j, _jz = _rd.sanitize_numbers(_j)
            if _jz:
                log('★ 回退下发：投影后二次净化 %d 个值' % _jz)
            plain = json.dumps(_j, ensure_ascii=False, allow_nan=False).encode('utf-8')
            log('★ 关卡全解锁（回退路径）：m_volume volume_1..8 = true；PVP 已钉离线；货币已按钱包投影')
    except Exception as _e:
        # ★ 钱包/传承投影失败不能返回「无存档」。客户端对任何 errcode!=0 都会置
        #   isReset=Y 并进入建号，继续操作会归档清空当前角色。这里按原档继续，
        #   至少保证关卡解锁与离线状态；货币等字段沿用存档自身值。
        log('角色下发投影失败，按原档继续（关卡仍解锁）：%s' % _e)
        try:
            if _j is None:
                _lg_role, _lg_used = _load_role_save_with_fallback(p)
                if not isinstance(_lg_role, dict):
                    raise ValueError('存档无法解析')
                _j = [_lg_role]
                log('★ 下载：活档 JSON 损坏，已回退 %s'
                    % os.path.basename(_lg_used or (p + '.lastgood')))
            import fz_api.role_data as _rdf
            _j, _ = _rdf.sanitize_numbers(_j)
            if isinstance(_j, list) and _j and isinstance(_j[0], dict):
                _j[0]['m_volume'] = {'volume_%d' % i: True for i in range(1, 9)}
                _force_offline_pvp(_j[0])
            elif isinstance(_j, dict):
                _j['m_volume'] = {'volume_%d' % i: True for i in range(1, 9)}
                _force_offline_pvp(_j)
            plain = json.dumps(_j, ensure_ascii=False, allow_nan=False).encode('utf-8')
        except Exception as _e2:
            log('角色下发失败（无法回退编码）：%s' % _e2)
            return {'errcode': 1, 'errmsg': 'wallet sync failed', 'rand_t': time.time()}
    fzc.KNOWN[b'FZJH03'] = {'key': SESSION['key'], 'iv': b'PcIQIZifRalhZ88n'}
    return {'errcode': 0, 'data': fzc.encrypt(plain, b'FZJH03').decode('ascii'),
            'rand_t': time.time()}


def next_dataver():
    """★ 她 `ServerActionSystem:setDataVersion` 要求数字：

        dataVersion = tonumber(dataVersion)
        if type(dataVersion) ~= "number" then error("dataVersion must be number but get:...") end

    凡是走 `__saveAction(data.dataVer, ...)` 的接口（`createFistInfo`、`getFistFootInFo` …），
    应答里**必须**带 `data.dataVer`；否则它 `error()` 打断协程 ⇒ 界面卡死、也不弹错误框
    （本轮就是这么冻住的，logcat：`error:dataVersion must be number but get:nil`）。
    """
    SESSION['dataver'] = SESSION.get('dataver', 1) + 1
    return SESSION['dataver']


def dynamic_answer(path, headers=None, body=b''):
    """返回 (bytes, 说明) 或 None（None = 不接管）

    ★ 注意：不接管时**必须返回 None**，不能返回 (None, '')——否则调用方会
      拿着 None 去 len()，处理线程抛异常、连接被关，客户端只看到 responseCode=0
      （表现就是"网络错误，请重试"）。这个坑本轮踩过一次。
    """
    headers = headers or {}
    # ★ M1 · 引导配置：客户端启动第一步，决定三类 host。必须放在最前面。
    if path.endswith('/api/service/get_game_config'):
        return answer_get_game_config(headers), '★ 引导配置（三类 host 全部指向本机后端）'
    # ★ M1 · 版本信息：Java 侧 LauncherActivity:387-438 的更新闸门。
    #   契约（jadx LauncherActivity.java 逐行确认）：
    #     versionCode(Int) / versionName(String) / isOpen(String) / lowestVersionCode(Int)
    #     / url / md5 / size(Int) / updateWay(String)
    #   判定：if (versionCode > 已安装 versionCode && isOpen == "yes") ⇒ 弹「必须更新」并去下载
    #         否则 ⇒ 直接 startGameActivity() 进游戏
    #   我们不希望它去更新（官方 CDN 拿不到、也没必要），所以 versionCode 给 1 且 isOpen 给 "no"（双保险）。
    #   Java 使用与 get_uuid 相同的 JniNative.Decrypt；此请求可能先于会话握手，
    #   因此使用客户端已注册的固定资产密钥，握手前后均可解密。
    if path.endswith('/api/service_android/get_version_info'):
        # ★★ 注意外层包装：`{"errcode":0,"data":{...}}` —— 字段必须在 **data 里面**。
        #    实测踩坑：直接放顶层 ⇒ j.getJSONObject("data") 抛异常 ⇒ updateError()
        #    ⇒ 弹「新版本《放置江湖》更新失败，请稍后再试」（LauncherActivity.java:602）。
        return enc_jhhu02({
            'errcode': 0,
            'data': {
                'versionCode': 1, 'versionName': '2.1.02', 'lowestVersionCode': 1,
                'isOpen': 'no', 'url': '', 'md5': '', 'size': 0, 'updateWay': 'false',
                'ads': 'youmi',
            },
        }), '★ 版本信息（errcode=0 + data.versionCode=1/isOpen=no ⇒ 不更新，直接进游戏）'
    if path.endswith('/api/service/exchange_publickey'):
        return answer_exchange_publickey(), '我们发放会话密钥'
    # ★ M8 · 设备 ID 签发（2026-10-22 真机打通；此前 return None ⇒ --no-relay 下 404
    #   ⇒ 客户端 getInputStream() 抛 FileNotFoundException ⇒ 弹「未成功获取到设备ID」。）
    #
    #   契约三层互证（jadx `LauncherActivity$j.run` / `classes2.dex` dalvik 字节码 /
    #   `libcocos2dlua.so` 原生解密链路）：
    #     · 方法 GET，**无 query、无 body**；12 个参数全在**请求头**里，且
    #       nouce="" / sig="" / time="0" ⇒ 这个接口**不签名**，也**不带 userid**。
    #     · 应答必须 HTTP 2xx（非 2xx 时 getInputStream() 抛异常 = 空响应 = 失败）+ body 非空；
    #       客户端先 JniNative.Decrypt(body)，再 getInt("errcode") / getJSONObject("data") /
    #       getString("data.uuid") ⇒ 明文只能是 {"errcode":0,"data":{"uuid":"<非空>"}}。
    #       （data 若是字符串会抛 JSONException；errcode≠0 或 uuid 为空同样算失败。）
    #     · ★★ 必须用 enc_jhhu02，**不能**用 enc_session：
    #       native 的 JM::stringDecrypt 是**按容器魔数查表选 key**（isEncrypted 嗅探 → getKey 查表）。
    #       JHHU02 的 key/iv 由 JM::initLocalKey 从 .rodata(0x1183ac0 / 0x1183b00) **常驻注册**，
    #       **任何时刻都解得开**；而 FZJH03 会话钥要等 exchange_publickey 之后客户端才持有。
    #       这条链在启动早期，JHHU02 是**无条件安全**的选择 —— 客户端顺序怎样都不影响。
    #     · ★ 签发的是我们自己的权威身份：客户端对 uuid **只做 TextUtils.isEmpty**，
    #       不校验长度 / 字符集 / 是否等于上行值 ⇒ 与「私服自建 uuid 为权威、上行只当别名」
    #       的方针**完全兼容**。上行那个 uuid 是设备推导值（getUuidByDeviceInfo，32 位 hex），
    #       这里只记日志备查，不参与任何判定。
    if path.endswith('/api/service_android/get_uuid'):
        log('get_uuid 上行设备别名 uuid=%r（只记录，不参与判定）' % (headers.get('uuid') or ''))
        return enc_jhhu02({'errcode': 0, 'data': {'uuid': PRIVATE_UUID},
                           'rand_t': time.time()}), '★ 设备ID：签发私服权威 uuid=%s' % PRIVATE_UUID
    # ★ update_uuid **必须一并实现**，否则等于没接：
    #   客户端拿到 uuid 后**立刻** POST 它（LauncherActivity.java:222），只有它 errcode==0 才会把
    #   uuid 写进 SharedPreferences("extends")/fzjh_uuid，然后 JniNative.ss() 启动游戏；
    #   它失败 ⇒ Java 侧 z 仍为 true ⇒ **照样弹「未成功获取到设备ID，请稍后再试。」**
    #   正文 = Encrypt({"new_uuid":"<我们刚签发的>"}, "JHHU02") 的 hex 容器（不依赖它，故不校验）。
    #   按既定方针上行值只当**别名**：不落盘、不改账，直接 ack；这一步不签发任何东西。
    if path.endswith('/api/service_android/update_uuid'):
        # _decode_client_body 内部按魔数嗅探，吃 JHHU02 与 FZJH03 两种容器；解不开回 None，不影响 ack。
        log('update_uuid 上行别名回显=%r（只记录，不落盘）' % (_decode_client_body(body),))
        return enc_jhhu02({'errcode': 0, 'rand_t': time.time()}), \
            '★ update_uuid 确认（客户端据此落盘并启动游戏）'
    if path.endswith('/api/service_android/get_game_product_info'):
        # `WXPayEntryActivity.m33466H()`：POST FZJH03({"key": productKey})，
        # 读 `data.goods.name/real_price`、`data.yuanbao`(String)、`data.pay`(非空数组)。
        # 官方实现见 `service_routes.php` 的 `get_game_product_info` 路由 +
        # `Game::$ios_goods_list`；商品目录在我们内容层 `recharge.json` 里。
        import fz_api.shop_store as _SS
        _key = ''
        try:
            _b = json.loads(_decode_client_body(body) or '{}')
            if isinstance(_b, dict):
                _key = str(_b.get('key') or '')
        except Exception:                          # noqa: BLE001
            _key = ''
        _list = (_SS.recharge_products() or {}).get('list') or []
        _goods = next((x for x in _list
                       if isinstance(x, dict) and str(x.get('key')) == _key), None)
        if _goods is None:
            return enc_session({'errcode': 1, 'errmsg': '商品不存在'}), \
                '★ 支付商品信息：key=%r 不在充值目录' % _key
        _add = int(_goods.get('yuanbao') or 0)
        _cur = _purse_currency('yuanbao', 0, headers)
        return enc_session({
            'errcode': 0,
            'data': {
                'orderId': '%d%04d' % (int(time.time()), random.randint(0, 9999)),
                'goods': _goods,
                'yuanbao': '当前元宝 %d，充值 %d 元宝，充值后元宝为 %d。'
                           % (_cur, _add, _cur + _add),
                'pay': ['weixin', 'zhifubao'],
            },
        }), '★ 支付商品信息（%s：%s）' % (_key, _goods.get('name'))
    if path.endswith('/v1/checkUpdate'):
        # 官方对我们也回 {"errcode":1,"errmsg":"opps"}，客户端照样往下走；先照抄
        return enc_jhhu02({'errcode': 1, 'errmsg': 'opps'}), 'checkUpdate（照抄官方语义）'
    if path.endswith('/v1/getMd5List'):
        # ★★ M1 关键（M2 复核确认，UpdateLayer@0x663740 / checkAllFileMD5@0x66a820）：
        #    errcode == 0 ⇒ 客户端对清单内**全部 .lua** 逐字节比对 MD5，
        #                    任一不符即 setText("wjsh") = 「文件损坏, 请重启游戏」**永久卡死**（无逃生口）。
        #    errcode == 5 ⇒ 客户端置 s_isNeedCheckMd5=0，跳过全量校验、延时继续。
        #    ★ 这是官方自己的合法分支。实测：即便我们把清单重建到与官方 APK
        #      10473/10473 全命中，仍报「文件损坏」——因为清单是**加密 .lua 文件**的 md5，
        #      而热更新目录与 APK 内置版本会互相遮蔽，逐条对齐在实践中不可行。
        #      因此正确做法是 errcode=5 跳过校验（要恢复旧行为设 FZ_MD5LIST=check）。
        if os.environ.get('FZ_MD5LIST', 'skip') == 'check':
            tpl_name = 'v1_getMd5List.m1'
            tpl = load_template(tpl_name)
            if tpl is None:
                return None
            return enc_jhhu02(tpl), 'md5 清单（%s，errcode=0 触发全量校验）' % tpl_name
        return enc_jhhu02({'errcode': 5, 'errmsg': ''}), 'md5 清单 errcode=5 ⇒ 客户端跳过全量 MD5 校验'
    if path.endswith('/v1/updateFileList'):
        # ★ 2026-10-02：官方对这道题的应答逐字节抓包解密就是 {"errcode":1,"errmsg":"opps"}
        #   （work/boot_log.txt 13:50:26 官方转发抓包），客户端收到即走登录流程。
        #   没实现 = 404 → C++ 重试循环，卡「版本更新中(404:-1)」/「文件损坏」。
        return enc_jhhu02({'errcode': 1, 'errmsg': 'opps'}), 'updateFileList（照抄官方抓包）'
    # ------------------------------------------------------------------
    # ★★ 功能模块路由（`work/fz_api/*.py`）—— **放在最前面**，模块优先于下面这些旧的浅实现。
    #   1:1 还原有 500+ 接口，全塞这个文件里没法推进；一个功能一个模块，
    #   每个模块自带契约注释 + 从她自己的资源表取内容。
    #   （`fz_api.RESERVED` 里的启动关键接口不会被模块抢走。）
    # ------------------------------------------------------------------
    if path.startswith('/api/v5/'):
        try:
            import fz_api
            _ctx = fz_api.Ctx(path, headers, body, {
                'enc_session': enc_session, 'decode_body': _decode_client_body,
                'next_dataver': next_dataver, 'log': log, 'here': HERE,
                # ★ 2026-10-01：家园那几个"不带 mid"的接口（process_affair /
                #   process_pay_affairs / restore_user_map…）要靠它找回**玩家真正的家**，
                #   否则一律落到 '0' 号房 ⇒ 事务找不到（老板："缴纳地税说没有这项事务"）。
                'home_mid': _sticky_home_mid,
            })
            _r = fz_api.dispatch(_ctx)
            if _r is not None:
                return _r
        except Exception as _e:                     # noqa: BLE001
            log('[api] 路由异常：%s' % _e)

    if path.endswith('/api/v5/create_account'):
        return enc_session(create_account_stub(headers)), '★ 我们自己的建号应答'
    if '/api/v5/upload_user_file_' in path:
        # ★ 必须把 path 传下去：`_4` 是"本地档损坏/无用"通道，不能覆盖活档。
        return enc_session(save_upload(headers, body, path)), '★ 存档上传（我们收下并存盘）'
    if path.endswith('/api/v5/download_user_file_2'):
        _dl = save_download(headers)
        return enc_session(_dl), '★ 存档下载（我们自己的存档库）'
    if path.endswith('/api/v5/get_game_user_info_2'):
        # ★★ 这是**登录数据总契约**：`ControllLayer:startGame()` → `Account:getGameUserInfo`
        #    → `initUserDataFromWeb(data)`（`ControllLayer.lua:2487-2740`）。
        #    它读的字段（全部实测确认）：idauth / account / role / notice / is_cheat /
        #    **jiayuantch** / **hometch** / task / selfCreateSkill / redDot /
        #    bag_level / warehouse_level / arsenal_level / weaponhold_level /
        #    usedUiId / flag_4399 / isWhiteList / transferSign / mcmrestrictId /
        #    meridianTalentPage / challengeMapCompleted
        #
        # ★★ 其中两条是**家园系统的生死开关**（`ControllLayer.lua:2633-2648`）：
        #       if data.jiayuantch == true then JIAYUAN_SYSTEM_IS_OPEN = true
        #       else                            JIAYUAN_SYSTEM_IS_OPEN = false end
        #       if data.hometch.switchs == 1 then role:setInheritFlag("家园引导", 2) end
        #    我们以前没给 `jiayuantch` ⇒ 每次登录都把家园**关掉**，
        #    于是点购房 NPC 得到 `HomelandUtil:sysIsOpen()` 的「该系统暂未开放。」
        #    （老板遇到的正是这个 —— 不是引导没做，是开关被我们关了。）
        #    而 `hometch.switchs=1` 会把 `家园引导` 直接补成 2（所以那个标记老是变回 2）。
        #
        # ★ `usedUiId`：换主界面皮肤（`HouseSkin:setSkinId`），
        #   取值 `default` / `uijiemian1..6`（`res/script/skin/UISkinlistConfig.lua`）。
        # ★★ 2026-10-04 方案二（老板定）：家园开关**动态化**——按玩家档里的
        #   「家园引导」可传承标记决定：引导未完成（<2）⇒ jiayuantch=false / switchs=0
        #   ⇒ 尤三在通泗门出现、可走完整引导；引导完成（≥2）⇒ true/1 ⇒ 家园直接开放。
        #   以前写死 switchs=1 ⇒ 每次登录强制把引导补成 2 ⇒ 尤三永远不刷
        #   （客户与老板"找不到尤三"的最终根因）。
        _jy_flag = 0
        _jy_reset = 0
        _jy_open = False
        _sr = {}
        try:
            _sp = _canonical_save_path()
            if os.path.exists(_sp):
                with open(_sp, encoding='utf-8') as _f:
                    _sj = json.load(_f)
                _sr = _sj[0] if isinstance(_sj, list) and _sj else _sj
                _jy_flag = int(float((_sr.get('_inherit_flags') or {}).get('家园引导') or 0))
        except Exception as _e:
            log('[家园] 读引导标记失败（按 0）：%s' % _e)
        # ★★ 2026-10-24（家园前置任务完成却不激活）：除了看「家园引导」标记，还要看
        #   **服务端自己的开启记账**。原因是一个死锁：
        #       客户端把标记写成 2 的唯一常规路径是 `ControllLayer` 收到 `hometch.switchs==1`，
        #       而 `switchs==1` 又要求标记已 >= 2 ⇒ 玩家正常游玩永远到不了 2。
        #       真正该表示"已开启"的信号是 `get_home_switch`（扬州尤三「家园开启」动作）成功。
        #   现在只要那个接口成功过一次，这个账号就永久开放家园。
        try:
            _op = _scoped_path('jy_open_state.json')
            if os.path.exists(_op):
                with open(_op, encoding='utf-8') as _f:
                    _od = json.load(_f)
                _ouid = str((_sr or {}).get('userid') or PRIVATE_USERID)
                _okeys = [_ouid]
                try:
                    import fz_api.identity as _IDJ
                    _orid = _IDJ.active_role_id()
                    if _orid and _orid not in ('', 'empty', 'legacy'):
                        _okeys.append('role:' + _orid)
                    _okeys.append('account:' + _IDJ.account_id())
                except Exception:                  # noqa: BLE001
                    pass
                _jy_open = any(bool((_od or {}).get(_k)) for _k in _okeys)
        except Exception as _e:
            log('[家园] 读开启记账失败（按未开启）：%s' % _e)
        _jy_done = (_jy_flag >= 2) or _jy_open
        # ★★ 2026-10-04 家园引导一次性清洗（老板要求：让老玩家也能体验尤三剧情）★★
        #   老客户档里的「家园引导=2」全是当年测试写进去的（种子档遗留），玩家本人
        #   从没走过尤三引导 ⇒ 对"标记已完成"的账号下发一次 reset=1（客户端把标记
        #   归零 ⇒ 尤三重新出现 ⇒ 引导走完标记自然回 ≥2 ⇒ 下次登录按已完成放行）。
        #   每账号只发一次（本账本记账），不会反复重置。
        # ★ 快照清洗只看**引导标记**（`_jy_flag>=2`），不能因为 `_jy_open` 触发：
        #   已经靠 `get_home_switch` 开过家园的账号，不该被"再来一次引导"打扰。
        if _jy_flag >= 2:
            try:
                _rz_p = _scoped_path('jy_reset_state.json')
                _rz = {}
                if os.path.exists(_rz_p):
                    with open(_rz_p, encoding='utf-8') as _f:
                        _rz = json.load(_f)
                # ★★ 2026-10-21：按**角色**记账，而不是按私服固定 userid。
                #   以前 key 恒为 `783783` ⇒ 一旦重置过一次，之后每个新角色
                #   （userid 783784/783785/783786…）都拿不到 reset ⇒ 家园引导
                #   永远停在 2 ⇒ 新角色第一次购房走的是"再买一套"的分支。
                _rz_uid = str((_sr or {}).get('userid') or PRIVATE_USERID)
                if not _rz.get(_rz_uid):
                    _jy_reset = 1
                    _rz[_rz_uid] = int(time.time())
                    with open(_rz_p, 'w', encoding='utf-8') as _f:
                        json.dump(_rz, _f, ensure_ascii=False)
                    log('[家园] 引导清洗：下发 reset=1（userid=%s，标记 %d→0，尤三将重新出现）'
                        % (_rz_uid, _jy_flag))
            except Exception as _e:
                log('[家园] 引导清洗记账失败（不发 reset）：%s' % _e)
        # 皮肤由 inherit_skin 按账号键保存；登录时使用同一个键读取。
        _used_ui = OUR_SKIN
        try:
            with open(_scoped_path('inherit_skin_state.json'), encoding='utf-8') as _f:
                _sk_state = json.load(_f)
            _sk_players = (_sk_state or {}).get('players') or {}
            try:
                import fz_api.role_data as _RD
                _sk_uid = _RD.account_key()
            except Exception:                      # noqa: BLE001
                _sk_uid = str((_sr or {}).get('userid') or PRIVATE_USERID)
            _sp = (_sk_players.get(_sk_uid)
                   or _sk_players.get(str((_sr or {}).get('userid') or ''))
                   or _sk_players.get('default') or {})
            if isinstance(_sp, dict):
                _used_ui = str(_sp.get('usedUiId') or OUR_SKIN) or OUR_SKIN
        except Exception:                          # noqa: BLE001
            _used_ui = OUR_SKIN

        # ★ 2026-10-23（#8/#11）：背包/仓库等级。只在**精确命中配置档**时下发，
        #   查不到就不发（客户端按 weight 反查，见 Bag/WareHouse 的容错）。
        _lv_bag = _upgrade_level('bag', (_sr or {}).get('weight'))
        _lv_wh = _upgrade_level('warehouse', (_sr or {}).get('baseCkLimit'))
        _payload = {
            'account': {}, 'role': {},
            'usedUiId': _used_ui,
            'jiayuantch': _jy_done,             # ★ 家园系统：引导完成才开
            'hometch': {'switchs': 1 if _jy_done else 0,   # ★ 引导中不发补 2
                        'reset': _jy_reset},    # ★ 一次性清洗指令
            'is_cheat': False}
        if _lv_bag:
            _payload['bag_level'] = _lv_bag
        if _lv_wh:
            _payload['warehouse_level'] = _lv_wh
        # ★★ 2026-10-24：神兵两个上限。**语义不一样，别搞混**：
        #   · `arsenal_level`   → 客户端直接当「把数」写进 `bagShenBingNumLimit`（1..6 把）
        #   · `weaponhold_level`→ 客户端当「档位」，再 `getShenBingLimitByLevel()` 转成把数
        #                          （档位 1..11 → 10..20 把）
        #   以前两个都不发 ⇒ 客户端永远是构造默认值（携带 1 把 / 拥有 10 把），
        #   升级过一次的号重登后上限又掉回去。
        _lv_arsenal = 0
        _lv_weaponhold = None
        try:
            import fz_api.items_currency as _IC
            _lv_arsenal = int(float((_sr or {}).get('bagShenBingNumLimit') or 0))
            _lv_weaponhold = _IC._space_to_level(
                _IC._upgrade_table(5), (_sr or {}).get('shenBingNumLimit'))
        except Exception as _e:                    # noqa: BLE001
            log('[神兵] 上限反查失败（不下发）：%s' % _e)
        if _lv_arsenal > 0:
            _payload['arsenal_level'] = _lv_arsenal
        if _lv_weaponhold:
            _payload['weaponhold_level'] = _lv_weaponhold
        return enc_session({'errcode': 0, 'data': _payload,
            # ⚠️ 别的字段**不要乱加**：`arsenal_level/weaponhold_level` 给 0 会让
            #    `Bag:__getBagSpaceByLevel` 找不到 0 级配置直接 `error()`；
            #    `challengeMapCompleted: []` 会清空她的挑战副本通关记录。
            'rand_t': time.time()}), '★ 账号信息（皮肤=%s，家园引导=%d→家园%s，reset=%d，背包档=%s，仓库档=%s）' % (_used_ui, _jy_flag, '开' if _jy_done else '引导中', _jy_reset, _lv_bag, _lv_wh)
    if path.endswith('/api/v5/get_ui_theme_list'):
        # 换肤界面用的皮肤列表（`ChangeHouseSkin.lua:145-168` / `SkinThemeView:__init`）
        # 字段名照 `SkinThemeView:__init(info)` 抄：id/uiId/uiName/rarity/price/button/buttonbg/isBuy/buyTime/endTime/canBuy/type
        # ★★ 2026-09-28 修「苍黄翻复」bug：
        #   原来 `usedUiId` 写死成常量 `OUR_SKIN` ⇒ 点了「使用」之后**"使用中…"标记永不移动**，
        #   而且 `use_ui_theme` 在 `fz_api/inherit_skin.py` 里查的是另一份账（`uiThemes`，实测空）
        #   ⇒ 列表说"你有"、使用说"你没有"（老板报的「尚未拥有该皮肤」）。
        #   现在：`usedUiId` / `isBuy` **都读玩家真账** `work/inherit_skin_state.json`，
        #   与 `use_ui_theme` / `buy_ui_theme` 同源。**两处要改就一起改。**
        _skins_state = None
        try:
            with open(_scoped_path('inherit_skin_state.json'), encoding='utf-8') as _f:
                _skins_state = json.load(_f)
        except Exception:                            # noqa: BLE001
            _skins_state = None
        # 与 use_ui_theme 使用同一个账号键。
        try:
            import fz_api.role_data as _RD2
            _uid = _RD2.account_key()
        except Exception:                          # noqa: BLE001
            _uid = str(headers.get('userid') or headers.get('uuid') or 'default')
        _sp = {}
        if isinstance(_skins_state, dict):
            _players = _skins_state.get('players')
            if isinstance(_players, dict):
                _sp = _players.get(_uid) or _players.get('default') or {}
        if not isinstance(_sp, dict):
            _sp = {}
        _owned = [str(x) for x in (_sp.get('uiThemes') or []) if x]
        _used = str(_sp.get('usedUiId') or 'default') or 'default'
        lst = [{'id': 0, 'uiId': 'default', 'uiName': '默认界面', 'rarity': 1, 'price': 0,
                'button': '', 'buttonbg': '', 'isBuy': 1, 'buyTime': 0, 'endTime': 0,
                'canBuy': 0, 'type': 3}]
        for i in range(1, 7):
            _uiid = 'uijiemian%d' % i
            lst.append({'id': i, 'uiId': _uiid, 'uiName': '界面皮肤 %d' % i,
                        'rarity': i, 'price': 0,
                        'button': 'Image/UI/SkinUI/Skin_%d/mainBg.png' % i,
                        'buttonbg': 'Image/UI/SkinUI/Skin_%d/mainBg.png' % i,
                        # ★ 开发服档位：**全解锁**（isBuy 恒 1）。
                        #   与 `fz_api/inherit_skin.py` 的 `_skin_is_unlocked()` 同口径 —— 一起改。
                        'isBuy': 1,
                        'buyTime': 0, 'endTime': 0, 'canBuy': 0, 'type': 1})
        return enc_session({'errcode': 0, 'data': {'canghuangling': 999999,
                                                   'usedUiId': _used, 'list': lst},
                            'rand_t': time.time()}), \
            '★ 皮肤列表（7 套；使用中=%s，已购 %d 套；读 inherit_skin_state.json 真账）' \
            % (_used, len(_owned))
    if path.endswith('/api/v5/get_time'):
        now = time.time()
        return enc_session({'errcode': 0, 'data': {'time': int(now)}, 'rand_t': now}), '我们自己的时间'
    if path.endswith('/api/v5/get_token'):
        tok = binascii.hexlify(os.urandom(16)).decode('ascii')
        SESSION['token'] = tok
        save_session_token(tok)
        return enc_session({'errcode': 0, 'data': {'token': tok}, 'rand_t': time.time()}), '我们自己的 token'
    if path.endswith('/api/v5/get_partition_list2'):
        return enc_session(our_partitions()), '★ 我们自己的分区列表'
    if path.endswith('/api/v5/getWebConfig'):
        tpl = load_template('api_v5_getWebConfig')
        if tpl is None:
            return None
        tpl['rand_t'] = time.time()
        # ★ `Game:isCheckNewPackage()` 读的是本配置里的 `PackageChecklist[渠道][版本]`：
        #     本体里没有 "guanfang" 这个渠道 ⇒ `MapIsEmpty(...)` 为真 ⇒ 返回 NOT_NEED_CHECK
        #     ⇒ 排行等界面走"必须绑定邮箱"的分支（`MainLayer` 排行那段）。
        #   补上我们自己的渠道/版本为 true ⇒ 返回 NEED_CHECK_AND_IS_OPEN ⇒ 免绑邮箱即可打开。
        try:
            d = tpl.setdefault('data', {})
            pc = d.setdefault('PackageChecklist', {})
            pc.setdefault('guanfang', {})['2.1.02'] = True
        except Exception:                               # noqa: BLE001
            pass
        return enc_session(tpl), 'getWebConfig（官方内容模板 + 我们的会话密钥 + 渠道开关）'
    if path.endswith('/api/v5/getLianGongState') or path.endswith('/api/v5/getXiuLianState'):
        # `ServerActionSystem.lua`：`getXxxState` 读 `data.state`，客户端再判 `state == 1`
        return enc_session({'errcode': 0, 'data': {'state': 0}, 'rand_t': time.time()}), \
            '状态=0（练功/修行都没开）'
    if path.endswith('/api/v5/getLianGongData') or path.endswith('/api/v5/getXiuLianData'):
        # 同一族的 `getXxxData`：errcode==1 它当成"没有数据"
        # ★ 不能回 errcode=0 + 空 data —— 它会去索引 data.startAction ⇒ nil 报错 ⇒ 弹网络错误
        return enc_session({'errcode': 1, 'errmsg': 'no action', 'rand_t': time.time()}), \
            '数据=无（errcode=1）'
    if path.endswith('/api/v5/report_cheat'):
        return enc_session({'errcode': 0, 'rand_t': time.time()}), 'report_cheat ok'
    if path.endswith('/api/v5/get_user_designation'):
        # `MainLayer:checkIsHaveOfficial` → `getChenHao` 走这个接口；
        # 它直接读 `data.exam.guanzhi` / `data.exam.zhengji`（缺了会 error，主界面按钮就挂不上监听）。
        # ★ 2026-10-27：以前恒回 0，主界面每次登录都把客户端的 officialType 覆盖成 0，
        #   并触发 updateOfficialChengHao 删除 20000-20017 官职头衔（表现为“被罢官”）。
        try:
            import fz_api.role_data as _rd_desig
            _role = _rd_desig.current_role(None) or {}
        except Exception:                               # noqa: BLE001
            _role = {}
        if not isinstance(_role, dict):
            _role = {}

        def _intv(_v):
            try:
                return int(float(_v or 0))
            except (TypeError, ValueError):
                return 0

        _data = {'exam': {
            'guanzhi': _intv(_role.get('officialType')),
            'zhengji': _intv(_role.get('officialAchievement')),
        }}
        # 角色档被客户端清零时，用服务端考试账（角色级 state）兜底授官。
        if _data['exam']['guanzhi'] <= 0:
            try:
                import fz_api.identity as _IDD
                _mp = _IDD.role_state_path(None, 'map_shop_state.json')
                if not os.path.exists(_mp):
                    _mp = os.path.join(_IDD.here_of(), 'map_shop_state.json')
                with open(_mp, encoding='utf-8') as _mf:
                    _ms = json.load(_mf)
                _ex = ((_ms.get('exam') or {}).get('2') or {}) if isinstance(_ms, dict) else {}
                _eg = _intv(_ex.get('guanzhi')) if isinstance(_ex, dict) else 0
                if _eg > 0:
                    _data['exam']['guanzhi'] = _eg
            except Exception:                           # noqa: BLE001
                pass
        # 佳人称号 40001：只有角色档确实有才回 is_list=1；不知道就不回这个键，
        # 客户端 `if data.jiaren` 才处理，不会误删。
        try:
            _bt = _role.get('basicTitleData')
            _tl = _bt.get('titleList') if isinstance(_bt, dict) else None
            if isinstance(_tl, list) and any(str(_x) == '40001' for _x in _tl):
                _data['jiaren'] = {'is_list': 1}
        except Exception:                               # noqa: BLE001
            pass
        return enc_session({'errcode': 0, 'data': _data, 'rand_t': time.time()}), \
            '★ 官职/称号（exam=%s）' % _data['exam']
    if path.endswith('/api/v5/get_user_prestige'):
        # `FamilyPrestige.lua:70` 用 `prestigeData.total`（数字）去跟配置比大小；
        # 少了它就会 `attempt to compare nil with number`，主界面初始化被打断。
        # 兜底也必须读唯一钱包：以前恒 0，模块路由没命中时看起来像"声望没加"。
        _pr = _purse_currency('prestige', 0, headers)
        return enc_session({'errcode': 0, 'data': {
            'total': _pr, 'prestige': _pr, 'weiwang': 0, 'menpai': '', 'rank': 0, 'list': [],
        }, 'rand_t': time.time()}), '★ 门派威望（钱包兜底 %d）' % _pr
    if path.endswith('/api/v5/get_config_fuben'):
        # `SelectMapModel:entryMap`（:182-202）：
        #     if status==200 and errcode==0 then
        #         if data.status == 1 then self:_enterMap(mapId) else PopText("此章节暂未开放，敬请期待") end
        # ⇒ 只要 `data.status = 1` 就让进图；地图本体数据来自她**本地表**（Map:getMapById）。
        # ★ 2026-12-09：官方 `tbl_fuben` 目录（57 条）+ 当前 map.lua（70 张）
        #   已收录到 `fz_api/fuben_data.json`；已知但客户端没有的旧副本
        #   （fb311..fb318 旧户型）返回 status=0，避免 Map:getMapById(nil) 崩溃。
        #   未知 fbId 保持 status=1（自定义/测试地图仍可进）。
        _plain = _decode_client_body(body) or ''
        _m = re.search(r'fbId["\']?\s*[:=]\s*["\']?([A-Za-z0-9_]+)', _plain)
        _fb = _m.group(1) if _m else ''
        try:
            import fz_api.fuben_data as _FD
            _cfg = _FD.config(_fb)
        except Exception as _e_fd:                 # noqa: BLE001
            log('副本目录读取失败（按旧行为开放）：%s' % _e_fd)
            _cfg = {'status': 1, 'known': False}
        _data = {'status': _cfg.get('status', 1), 'dataVer': next_dataver()}
        for _k in ('fbId', 'known', 'name', 'title', 'summary', 'entryRoom1',
                   'entryRoom2', 'BGM', 'ouyuopen', 'state', 'conditions', 'awards',
                   'in_client_map', 'in_official_sql', 'official_name'):
            if _k in _cfg:
                _data[_k] = _cfg[_k]
        return enc_session({'errcode': 0, 'data': _data, 'rand_t': time.time()}), \
            '★ 副本配置 %s（status=%s，目录=%s）' % (
                _fb or '(空)', _data['status'],
                '有' if _cfg.get('known') else '无')
    # ★ 2026-10-21：`get_rank_list_4` / `get_board/<type>` 已由 `fz_api.misc_extra`
    #   接管（见 `_ep_get_rank_list_4` / `_ep_get_board`）—— 上面 `fz_api.dispatch`
    #   会先命中，所以这两块**内联浅实现已删**。删的原因不只是"死代码"：
    #   内联的 `get_board` 恒回**空榜**，一旦 dispatch 因故没命中，
    #   排查时会以为"排行榜本来就是空的"，把真正的 bug 藏起来。
    # `get_user_anecdote` 已由 `fz_api.challenge_map` 实现（轶闻值上限 90 + 入场扣点），
    # 这里不再内联，避免继续返回旧的 5 点上限。
    if path.endswith('/api/v5/challengemap_unfinished'):
        # 「江湖轶闻」入口：`SelectMapMenuPresenter:setButtonNewMap`（:42）→
        #   `ChallengeMapSystem:isChallengeMapReconnection` → GET challengemap_unfinished
        #   回调拿 `arg.status`：0=可以进 / 1=上次没打完（问是否继续）/ 2=超时
        #   ★ 少了 `status` 会走到 `error("非法状态" .. status)`（nil 拼接直接报错）
        return enc_session({'errcode': 0, 'data': {'status': 0, 'dataVer': next_dataver()},
                            'rand_t': time.time()}), '★ 江湖轶闻·未完成副本检查（status=0 可进）'
    if path.endswith('/api/v5/get_house_store_list'):
        # 购房列表：`BuyHouseLayer:refreshList`（:264 起）
        #   读 data.list（房型数组）/ data.isBuy / data.point（银票）/ data.removeYb / data.costYb
        #   每个房型至少要有 fqId / name / typedsc / cost（`getFangQi` + `getFangQiTemplateById`）
        # ★ 必须放在下面的 `get_store_list_4` **之前**：
        #   之前我用 `'store_list' in path` 一把抓，把 `get_house_store_list` 也
        #   劫持成了商城的货架数据 ⇒ 她拿到错结构直接弹「网络错误, 请重试」（老板遇到的）。
        # ★★ 2026-10-21 用户要求「家园数据不要自造」：
        #   原先是**写死 3 个房型**，而官方 `res/script/others/familylist.lua`
        #   的「房契模板」有 **152 条**、「房屋地皮」有 **1088 条**。
        #   这里改成**表驱动**（字段与客户端 `BuyHouseLayer:refreshList` 一一对应：
        #   `fqId / name / typedsc / cost / roomnum`）。
        _houses = []
        try:
            import fz_luatable          # ★ 宿主没有模块级导入，不写这句会 NameError 被吞
            _fl = fz_luatable.load_lua_table(_fz_res('others', 'familylist.lua')) or {}
            _tpl = _fl.get('房契模板') or {}
            for _k in sorted(_tpl.keys(), key=lambda x: int(str(x)) if str(x).isdigit() else 0):
                _v = _tpl.get(_k)
                if not isinstance(_v, dict) or not _v.get('fqId'):
                    continue
                _houses.append({
                    'fqId': str(_v.get('fqId')),
                    'name': _strip_color(_v.get('name') or ''),
                    'typedsc': _v.get('typedsc') or '',
                    'cost': int(float(_v.get('cost') or 0)),
                    'roomnum': int(float(_v.get('roomnum') or 0)),
                    'level': int(float(_v.get('level') or 0)),
                    'levelcost': int(float(_v.get('levelcost') or 0)),
                    'roomlist': _v.get('roomlist') or '',
                    'hxId': _v.get('hxId') or '',
                })
            _houses.sort(key=lambda r: (r['cost'], r['fqId']))
        except Exception as _he:                        # noqa: BLE001
            log('[家园] 读官方房契模板失败：%s' % _he)
        if not _houses:
            _houses = [{'fqId': 'yangzhou001', 'name': '普通房屋', 'cost': 1500, 'roomnum': 5,
                        'typedsc': '这是一间普通的房屋，空间十分狭小，仅有一个卧室、仓库。'}]
        # ---- 掮客：当天只摆 HOUSE_OFFERS 种户型 + 元宝刷新（见文件上方说明）----
        _hs_plain = _decode_client_body(body) or ''
        _hs_npc = 'broker'
        _m_npc = re.search(r'npcId["\']?\s*[:=]\s*["\']?([A-Za-z0-9_]+)', _hs_plain)
        if _m_npc:
            _hs_npc = _m_npc.group(1)
        _m_ref = re.search(r'is_refresh["\']?\s*[:=]\s*["\']?([YNyn])', _hs_plain)
        _hs_refresh = bool(_m_ref and _m_ref.group(1).upper() == 'Y')
        _hs_spent = 0
        try:
            _shop = _house_shop_state()
            _npcs = _shop.get('npcs') if isinstance(_shop.get('npcs'), dict) else {}
            _prev = _npcs.get(_hs_npc) if isinstance(_npcs.get(_hs_npc), dict) else {}
            _same_day = str(_prev.get('day') or '') == time.strftime('%Y-%m-%d')
            _prev_refresh = int(_prev.get('refresh') or 0) if _same_day else 0
            # 当天**首次**刷新免费，之后每次 HOUSE_REFRESH_YB（她 `setTextDesc` 的文案口径）
            _cost_yb = 0 if _prev_refresh == 0 else HOUSE_REFRESH_YB
            if _hs_refresh and _cost_yb > 0:
                import fz_api.wallet as _W2
                if _W2.spend(headers, 'yuanbao', _cost_yb, ref='house refresh') is None:
                    return enc_session({'errcode': 1, 'errmsg': '元宝不足，无法刷新',
                                        'rand_t': time.time()}), \
                        '★ 购房列表刷新被拒：元宝不足（需 %d）' % _cost_yb
                _hs_spent = _cost_yb
            _node = _house_offers(_shop, _hs_npc, [r['fqId'] for r in _houses],
                                  reroll=_hs_refresh)
            _house_shop_save(_shop)
            _by_fq = {r['fqId']: r for r in _houses}
            _picked = [_by_fq[k] for k in (_node.get('offers') or []) if k in _by_fq]
            if _picked:
                _houses = _picked
            # `costYb` = **下次**刷新的价格（0 ⇒ 她显示「此次刷新免费」）
            _hs_cost = 0 if int(_node.get('refresh') or 0) == 0 else HOUSE_REFRESH_YB
        except Exception as _hse:                       # noqa: BLE001
            log('[家园] 购房货架处理失败（回整表）：%s' % _hse)
            _hs_cost = 0
        # 是否已购房 / 银票余额：读**统一钱包**，不再写死 99999
        _hs_point = 0
        _hs_isbuy = False
        try:
            import fz_api.wallet as _W
            _hs_point = int(_W.get(headers, 'yinpiao', 0))
            _own = _read_own_home()
            _hs_isbuy = bool(_own.get('fqId'))
        except Exception:                               # noqa: BLE001
            pass
        return enc_session({'errcode': 0, 'data': {'list': _houses, 'isBuy': _hs_isbuy,
                                                   'point': _hs_point,
                                                   'removeYb': _hs_spent,
                                                   'costYb': _hs_cost,
                                                   'dataVer': next_dataver()},
                            # ⚠️ `isBuy` 必须是 **false / 不出现**：她写的是 `if _isBuy then`
                            #    （`BuyHouseLayer`），而 **Lua 里 0 是真** ⇒ 回 0 会弹出
                            #    「购买新的房屋将会替换你之前的房屋…确定重复购房请输入"确定"」。
                            'rand_t': time.time()}), \
            '★ 购房列表（掮客 %s，今日 %d 种户型，刷新 -%d 元宝 / 下次 %d，isBuy=%s）' \
            % (_hs_npc, len(_houses), _hs_spent, _hs_cost, _hs_isbuy)
    if '/api/v5/get_npc_store_list' in path:
        # 背包里的「市侩」页签（游商）：`HttpManager:getNewNpcChapmanItemList`（:2265）
        #   契约先给一个"空商铺"的最小结构，别让它拿到商城的货架。
        return enc_session({'errcode': 0, 'data': {'list': [], 'items': [], 'state': 0,
                                                   'dataVer': next_dataver()},
                            'rand_t': time.time()}), '★ 市侩（游商）商品列表（空表）'
    if path.endswith('/api/v5/get_yuanbao'):
        # `StoreLayer:refreshYuanBaoNumber`（:170-181）：
        #   `self.Text_count:setString("我的元宝："..data.yuanbao)` ——
        #   **少 data.yuanbao 就 attempt to concatenate**（冷启动实测抓到，
        #   走宽容兜底只回 dataVer 不够）。同时 `User:setRoleAttr("yuanbao", ...)`。
        # ★ 2026-11-25（接口审计 WALLET-04）：读取失败时不能回 99999。
        #   客户端会把它 setRoleAttr 进角色档，下次上传被钱包对账当成真钱入账。
        #   读取失败就按 0（真实钱包不可用时宁可显示 0，也不能凭空造钱）。
        _yb = _purse_currency("yuanbao", 0, headers)
        return enc_session({'errcode': 0, 'data': {'yuanbao': _yb, 'dataVer': next_dataver()},
                            'rand_t': time.time()}), '★ 我的元宝（%d，读真钱袋）' % _yb
    if '/api/v5/get_limit_package' in path:
        # ★★ 官方限时礼包详情（`NewXianShiLayer:getDateFromWeb` → `getXianShiGiftBag`
        #   → `HttpManager.lua:2104` 拼 `get_limit_package/<itemId>`）。
        #   ★ 这个接口原先**根本没实现** ⇒ 点「限时」礼包只会 `PopText(errmsg)`，
        #     表现为"礼包点不动"。数据现在来自官方抓包
        #     （`data/content/limit_package.json`，16/16 全部 errcode=0）。
        _lp_iid = path.split('get_limit_package', 1)[1].strip('/').split('?')[0]
        try:
            import fz_api.shop_store as _lps
            _pkg = _lps.limit_package_payload(headers, _lp_iid)
        except Exception as _lpe:                    # noqa: BLE001
            log('[限时礼包] 取 %s 失败：%s' % (_lp_iid, _lpe))
            _pkg = None
        if _pkg is None:
            return enc_session({'errcode': 1, 'errmsg': '礼包不存在',
                                'rand_t': time.time()}), \
                '★ 限时礼包 %s 不在官方内容层' % _lp_iid
        return enc_session({'errcode': 0, 'data': _pkg, 'rand_t': time.time()}), \
            '★ 官方限时礼包 %s（%d 件内容，价 %s，已购 %s/%s）' \
            % (_lp_iid, len(_pkg.get('list') or []), _pkg.get('price'),
               _pkg.get('buy_times'), _pkg.get('limit_num'))
    if path.endswith('/api/v5/get_store_list_4'):
        # `StoreLayer:refreshStoreList`（:96-140）：
        #     list = data.list（**数组**，用 ipairs 遍历；每项 {name=..., items={...}}）
        #     User:setRoleAttr("yuanbao", data.yuanbao)；Text_count = "我的元宝："..data.yuanbao
        #     `self.goodsType` 是**数字下标**，初值 2（`StoreLayer.lua:29`），
        #     `createOneType` 里页签名表是 `{"限时","商城","关卡","神功"}`（:902）
        #     ⇒ `list[2]` 必须是"商城"那一格！只给 1 个元素 ⇒ `list[2]["items"]`
        #       直接 `attempt to index a nil value`（本轮抓到的真错）。
        #     setPanelMingShi(data.yueka_expired_time) / setButtonYaShi(data.yashi_*) / 观影堂特权
        # ★ 货架内容：用她自己的两张表 join 出来的（`work/fz_build_store_goods.py`）——
        #     `res/script/store/storeItem.lua` 的 `shangchengwupin`（名字/价格/描述）
        #     × `res/script/store/shoplist.lua`（itemId → icon）
        #   客户端 `createPanelItem` 要的字段：id / itemId / name / icon / price / number / itype
        # ★★ 2026-10-21：**官方数据优先**（用户决策「商城数据不应以本地应用包内数据为准」）
        #   实测证明客户端表推出来的货架与官方**严重不符**：
        #     · 官方「商城」只有 **11 件**（而 `storeItem.shangchengwupin` 里有 44 件带价物品）
        #     · 官方「关卡」卖 `volume_2..7`、价 100/200/150/150/100/100；
        #       `storeItem` 里的 `fuben21-30=300` 是**另一套编号**，不是货架价
        #     · 官方「限时」itype=**100**（客户端 `StoreLayer.lua:518` 为它开 NewXianShiLayer）
        #     · 官方「神功」itype=**12**
        #   ⇒ 内容层里有官方抓包就**整段照用**，一件不增一件不减；没有才回退到表格推导。
        _official_list = _official_store_list()
        if _official_list is not None:
            _shelves = _official_list
            # ★★ 2026-10-21：官方「商城」页签只有 11 件，**不含**名士/雅士身份。
            #   原版这两样是应用商店订阅（IAP），私服没有支付渠道 ⇒ 必须用元宝
            #   提供一个等价入口，否则玩家**永远无法获得名士/雅士**。
            #   所以把私服特权商品**追加**在官方 11 件之后（不覆盖、不删官方货）。
            try:
                import fz_api.shop_store as _pss
                _priv_rows = _pss.privilege_shelf_rows()
                for _shelf in _shelves:
                    if _shelf.get('name') == '商城':
                        _shelf['items'] = list(_shelf.get('items') or []) + _priv_rows
                        break
                log('[商城] ★ 官方货架 + 私服特权商品 %d 件（名士/雅士用元宝开通）'
                    % len(_priv_rows))
            except Exception as _pe:                  # noqa: BLE001
                log('[商城] 追加特权商品失败：%s' % _pe)
            # ★★ 限时特权类（八方游侠/掌门令/包月分身符）要向客户端下发 `expired_time`：
            #   `StoreLayer:createPanelItem` 对 `specialItem` 命中的件读它算剩余天数、
            #   并在 `expired_time > GetTime()+60` 时把该件标成「已购买」。
            #   我们之前完全没给 ⇒ 买完也显示"可购买"、客户端也不开增益。
            try:
                import fz_api.items_currency as _icb
                for _shelf in _shelves:
                    for _it in (_shelf.get('items') or []):
                        if _it.get('itemId') in _icb.BUFF_DAYS:
                            _it['expired_time'] = _icb.buff_expiry(headers, _it['itemId'])
            except Exception as _be:                  # noqa: BLE001
                log('[商城] 下发限时特权到期时间失败：%s' % _be)
        else:
            _goods = _store_shelves()
            _limit = _goods['限时']
            # ★ 2026-09-28：原版「商城」页签是**服务端钦定的 11 件**（老板截图），
            #   不是按 `shangchengwupin` 自动筛（那样会出 9 件且对不上原版）。
            try:
                import fz_api.shop_store as _shst
                _mall = _shst.mall_shelf_rows()
            except Exception as _me:                      # noqa: BLE001
                log('[商城] 取原版 11 件清单失败，回退自动筛：%s' % _me)
                _mall = _goods['商城']
            # ★ 2026-10-01 老板指示：资源礼包单独占「商城」这一栏
            try:
                import fz_api.shop_store as _shst2
                _mall = _shst2.test_pack_shelf_rows(groups=('resource',)) + _mall
            except Exception as _re:                      # noqa: BLE001
                log('[商城] 资源礼包上架失败：%s' % _re)
            # ★ 2026-10-03 客户要求：商城里加「江湖名士 / 江湖雅士」特权兑换
            try:
                _mall = _mall + _shst2.privilege_shelf_rows()
            except Exception as _pe:                      # noqa: BLE001
                log('[商城] 特权商品上架失败：%s' % _pe)
            _stage = _goods['关卡']
            _sg = _goods['神功']
            _shelves = [{'name': '限时', 'items': _limit}, {'name': '商城', 'items': _mall},
                        {'name': '关卡', 'items': _stage}, {'name': '神功', 'items': _sg}]
        # ★ 2026-11-25（接口审计 WALLET-04）：读取失败时不能回 99999。
        #   客户端会把它 setRoleAttr 进角色档，下次上传被钱包对账当成真钱入账。
        #   读取失败就按 0（真实钱包不可用时宁可显示 0，也不能凭空造钱）。
        _yb = _purse_currency("yuanbao", 0, headers)
        # ★ 2026-10-03：名士/雅士到期时间改从 shop_store 的 `privileges` 账本读
        #   （买「特权兑换」后 +30 天就体现在这里；雅士缺省仍视为已拥有——L3d 决策）
        # ★ 2026-10-21 修正：`_shst2` 原先只在"表格推导"那个 `else` 分支里 import，
        #   一旦走**官方内容层**分支它就**未定义** ⇒ `NameError` 被下面这个
        #   `except` 吞掉 ⇒ 特权到期时间恒为默认值（名士 0 / 雅士 现在+30 天）。
        #   这种"兜底把错误吃掉"的写法最容易让功能静默失效，所以这里显式先 import。
        try:
            import fz_api.shop_store as _shst2          # noqa: F811
        except Exception as _ie:                        # noqa: BLE001
            _shst2 = None
            log('[商城] 无法导入 shop_store：%s' % _ie)
        # ★★ 2026-10-22 用户决策：**账户初始化就是 0**，要什么去商城买。
        #   所以回落默认值从「名士 0 / 雅士 现在+30 天」改成 **0 / 0（两个身份都未拥有）**。
        #   旧默认是单机私服没有支付渠道时的权宜（见下面那段 2026-09-28 的注释），
        #   但它让"初始化为 0"在面板上自相矛盾：名士 0 显示「未获得该身份」、
        #   雅士 0 却显示「已拥有 30 天」。现在统一 —— 雅士走商城的「特权兑换」买，
        #   `shop_store._grant_privilege_days` 会写入真实到期时间。
        _PRIV_DEFAULT = {'yueka_expired_time': 0, 'yashi_expired_time': 0}
        try:
            _priv = (_shst2.privilege_expired(headers) if _shst2 else None) or dict(_PRIV_DEFAULT)
        except Exception as _pe:                        # noqa: BLE001
            log('[商城] 读特权账本失败：%s' % _pe)
            _priv = dict(_PRIV_DEFAULT)
        # ★ 雅士福利点：**两个名字都要给**。同一个 `webRoleData` 里，
        #   `StoreLayer.lua:133` 读下划线 `yashi_welfare_point`，
        #   而 `ControllLayer.lua:2596` 读驼峰 `yashiWelfarePoint`
        #   （`if webRoleData.yashiWelfarePoint then ... setCanExchange(>0)`）。
        #   只给一个 ⇒ 另一个是 nil ⇒ 商城/雅士面板的「可兑换」红点判断落空。
        #
        # ★★ 2026-10-22：取值策略收进 `shop_store.welfare_point_out(ctx)` ——
        #   它**同时**是雅士面板「申请 / 领取专属福利」的唯一分叉依据（未拥有也显示
        #   「领取专属福利」就是它 >0 导致的），也是兑换页的支付手段，一个数管两头。
        #   完整取舍写在那个函数的 docstring 里。这里只管调用，不再自己 open 文件
        #   —— 原先是直接读**全局** `misc_extra_state.json`，不走按账号隔离。
        try:
            _yashi = int(_shst2.welfare_point_out(headers) if _shst2 else 0)
        except Exception as _ye:                        # noqa: BLE001
            log('[商城] 读雅士额度失败：%s' % _ye)
            _yashi = 0
        # ★★ 老板 2026-09-28 报「江湖雅士面板的『领取专属福利』点了没反应」。
        #   根因：`yashi_expired_time` 原来是**硬编码 0**，而客户端
        #   `StoreLayer.lua:783-785` 对 `expired_time <= 0` 会**抬成"现在"**：
        #       if expired_time == nil or expired_time <= 0 then expired_time = GetTime() end
        #   然后 `YaShiLayer:initState()`：
        #       YaShiTime - GetTime() = 0  ⇒  既不 > buyTimeLimit(24h) 也不 ==0
        #       ⇒ state 永远到不了 2（已领取），且 `YaShiTime ~= 0 and > GetTime()` 为假
        #       ⇒ 面板显示「未获得该身份」、领取链路走不通。
        #   雅士身份本来就是"买月卡/雅士后服务端加到期时间"，单机私服没有充值，
        #   所以这里给一个**未来到期时间**（= 视为已拥有雅士权益）。
        # （2026-10-03 起雅士到期时间由 shop_store.privileges 账本决定，见 _priv）
        return enc_session({'errcode': 0, 'data': {
            'status': 'OPEN', 'yuanbao': _yb, 'list': _shelves,
            'yueka_expired_time': _priv['yueka_expired_time'],
            'yashi_expired_time': _priv['yashi_expired_time'],
            'yashi_welfare_point': _yashi,
            'yashiWelfarePoint': _yashi,
            'privilege_expired_time': 0, 'privilege_remaining_watches': 0,
            'dataVer': next_dataver()},
            'rand_t': time.time()}), \
            '★ 商城列表（%s，雅士点 %d，名士到期 %s，雅士到期 %s）' \
            % (' / '.join('%s %d' % (s.get('name'), len(s.get('items') or []))
                          for s in _shelves),
               _yashi,
               time.strftime('%Y-%m-%d', time.localtime(_priv['yueka_expired_time']))
               if _priv['yueka_expired_time'] > 0 else '未拥有',
               time.strftime('%Y-%m-%d', time.localtime(_priv['yashi_expired_time'])))
    if path.endswith('/api/v5/is_changed_name'):
        # ★ 她的契约（`RankingUI.lua:217-226`）：
        #       HttpManagerEx:getIsChangedName(function(status, errcode, ...)
        #           if 200 == status then
        #               if 0 == errcode then showSetNameLayer()      -- 弹"请将您的尊姓大名登记在排行榜上"
        #               else                    uploadUserData("paihang") ...
        #   ——**只看 errcode，根本不看 data.isChanged**！
        #   ⇒ 只要回 errcode=0，**每次打开排行都会弹改名框**，骰子一掷名字就变了
        #     （老板反馈的"每次登录名字都变"就是这个）。
        #   正确做法：没登记过 → errcode=0（弹框）；登记过 → errcode≠0（直接进榜）。
        # ★★ 2026-10-21 修「起名字流程永远不出现」：
        #   以前只看全局文件 `name_changed.txt` 是否存在 —— 只要**任何一个**角色
        #   登记过，之后所有新角色/新存档位都会被跳过（实测：name_changed.txt 是
        #   10-20 的旧文件，17:21 新建的角色从没被要求起名）。
        #   现在按**当前角色档的名字**判断：还是默认名 ⇒ 弹框；改过 ⇒ 直接进榜。
        import fz_api.role_data as _rd
        _nm = str((_rd.current_role() or {}).get('name') or '').strip()
        registered = _nm not in ('', '无名', '无名少女', '无名小辈', '继承者', '无名侠客')
        return enc_session({'errcode': 1 if registered else 0,
                            'data': {'isChanged': 1 if registered else 0,
                                     'dataVer': next_dataver()},
                            'rand_t': time.time()}), \
            '是否改过名（当前名字=%r ⇒ errcode=%d）' % (_nm, 1 if registered else 0)
    if path.endswith('/api/v5/update_username'):
        # ★★ 2026-10-21：直接把名字写进**唯一角色档**。
        #   以前只把上行原文写进一个全局标记文件，角色档里的 name 还是默认值 ——
        #   "提示设置成功、榜上还是旧名"。
        _nm = str(_decode_client_body(body) or '')
        _m = re.search(r'name["\']?\s*[:=]\s*["\']?([^"\',}]+)', _nm)
        _new_name = (_m.group(1).strip() if _m else '')
        if _new_name:
            try:
                import fz_api.role_data as _rd
                _p = _rd.canonical_path()
                if os.path.exists(_p):
                    with open(_p, encoding='utf-8') as _f:
                        _j = json.load(_f)
                    _r = _j[0] if isinstance(_j, list) and _j else _j
                    if isinstance(_r, dict):
                        _old = _r.get('name')
                        _r['name'] = _new_name
                        _rd.write_json_atomic(_p, _j)
                        log('★ 登记排行榜名字：%r -> %r（已写入角色档）' % (_old, _new_name))
            except Exception as _e:              # noqa: BLE001
                log('登记排行榜名字失败：%s' % _e)
        return enc_session({'errcode': 0, 'data': {'dataVer': next_dataver()},
                            'rand_t': time.time()}), '★ 登记排行榜名字（%r）' % _new_name
    if '/api/v5/get_zhenpinge_lottery_list' in path:
        # 江湖珍品阁：`app/models/Action/JiangHuZhenPinGe.lua` 读这些字段（逐个扫出来的）：
        #   act_name / act_times / lottery_times / detail_time / detail_desc / end_time /
        #   currency / exchange_currency / exchangeCurrencyCount / breakevenNum / button /
        #   buy_good / prize / reward / msg / currencyVersion / dataVer /
        #   lottery_list / exchange_list（条目读 goodsId / icon / id / num / showType / showView）
        # ★ 内容用她自己的 `res/script/activity/shoplist.lua` 抽出来的活动商品
        #   （`work/tmp_actgoods.py` → boot_templates/api_v5_activity_goods.json，2041 件）
        # ★★ 契约来自 `app/models/Action/JiangHuZhenPinGe.lua:33-77`（逐行读出来的）：
        #   currency / exchange_currency 是 **对象** {id, name, count}
        #     （:51-61 读 .id/.name/.count —— 给数字就是 attempt to index a number value）
        #   buy_good 也是 **对象** {id, itemId, name}（:63-67）
        #   button 是 **数组**，`Presenters:__initButton` 定死 `for i = 1, 2`
        #     每项读 removeCurrency / imagePath(nil 有默认) / name / times
        #   lottery_list 条目：`getShowRewards` 读 id(=**商品id**) / num / showType(==1 才展示)
        #   exchange_list 条目：`__initExchangeList` 读 goodsId(=**商品id**)；`__updateExchangeUI`
        #     读 need / exchangeCount / name / title / introText / showView(客户端自算)
        # ★★ 这里的 id 必须是 `res/script/store/shoplist.lua` Sheet1 的**键**（"100001" 这种
        #   数字串），**不是 itemId**（"mianju1180"）—— `GoodsHelper:getGoodsResClass` 用的是键，
        #   拿 itemId 过去会直接 `error(... 未找到商品信息 id : jiu106)`，面板弹不出来。
        #   （`work/tmp_zpggoods.py` 从那张表里挑的货）
        _zp = load_template('api_v5_zhenpinge_goods') or {}
        _ag = _zp.get('lottery') or []
        _ae = _zp.get('exchange') or []
        _lot = [{'id': g['id'], 'num': 1, 'showType': 1} for g in _ag[:8]]
        _exc = []
        for i, g in enumerate(_ae[:8]):
            # ★ `number`（每次兑换**到手数量**）不能少：`JiangHuZhenPinGePresenters:362`
            #   `setTextDesc_3(name, 1 * exchangeRewardInfo.number)` —— nil 就
            #   "attempt to perform arithmetic on field 'number'"，兑换弹窗弹不出来。
            _exc.append({'id': i + 1, 'goodsId': g['id'], 'num': 1, 'number': 1,
                         'need': (i + 1) * 10, 'exchangeCount': 5,
                         'name': g.get('name') or g['id'],
                         # ★ title 在 `confirmExchange`（:318）里是
                         #   `tostring(reward.title)..""..tostring(reward.name)` —— 两个都给名字
                         #   会显示成「笃志笃志」，所以 title 留空。
                         'title': '',
                         'introText': g.get('dsc') or '', 'thankText': ''})
        _cur = {'id': 'zhenpinquan1', 'name': '珍品券', 'count': 9999}
        return enc_session({'errcode': 0, 'data': {
            'act_name': '江湖珍品阁', 'act_times': 1, 'lottery_times': 0,
            'detail_time': '长期开放', 'detail_desc': ['用珍品券兑换珍稀奖励', '每日可免费抽奖一次'],
            # ★ end_time 必须是**未来的 unix 时间戳**：`Presenters:exchangeReward`（:280-285）
            #   判断 `endTime < GetTime()` 就 PopText("活动已结束，无法兑换")，给 0 直接堵死兑换。
            'end_time': int(time.time()) + 30 * 86400,
            'currency': _cur, 'exchange_currency': dict(_cur),
            'exchangeCurrencyCount': 9999, 'breakevenNum': 5,
            'button': [{'times': 1, 'removeCurrency': 50, 'name': '抽1次'},
                       {'times': 5, 'removeCurrency': 240, 'name': '抽5次'}],
            'buy_good': {'id': 1, 'itemId': 'yuanbao', 'name': '元宝'},
            'prize': [], 'reward': {}, 'msg': '',
            'lottery_list': _lot, 'exchange_list': _exc, 'dataVer': next_dataver()},
            'rand_t': time.time()}), '★ 江湖珍品阁（%d 抽奖 + %d 兑换）' % (len(_lot), len(_exc))
    if '/api/v5/do_zhenpinge_lottery' in path:
        # `JiangHuZhenPinGe:doLottery`（:242-252）：
        #   data.prize            -> 发货（GoodsHelper:fromNetworkGrantGoods，数组）
        #   data.exchange_currency-> setExchangeCurrencyCount(数字！)
        #   data.currency         -> setCurrencyCount(数字！)
        #   data.lottery_times    -> setCurrRewardTimes(数字)
        _zp = load_template('api_v5_zhenpinge_goods') or {}
        _r = (_zp.get('lottery') or [{}])[0]
        _prize = ([{'id': _r.get('id'), 'itemId': _r.get('itemId'), 'name': _r.get('name'),
                    'icon': _r.get('icon'), 'num': 1}] if _r.get('id') else [])
        return enc_session({'errcode': 0, 'data': {
            'prize': _prize, 'currency': 9949, 'exchange_currency': 9999,
            'lottery_times': 1, 'currencyVersion': 0, 'dataVer': next_dataver()},
            'rand_t': time.time()}), '★ 珍品阁抽奖（发 %s）' % (_r.get('name') if _r else '空')
    if '/api/v5/exchange_zhenpinge_goods' in path:
        # `JiangHuZhenPinGe:exchangeItem`（:278-296）：data.reward 必须是**单个对象**
        #   （`table.insert(goodsList, rewardInfo)`），另读 msg / exchangeCurrencyCount(数字)
        _zp = load_template('api_v5_zhenpinge_goods') or {}
        _r = (_zp.get('exchange') or [{}])[0]
        return enc_session({'errcode': 0, 'data': {
            'reward': {'id': _r.get('id'), 'itemId': _r.get('itemId'),
                       'name': _r.get('name'), 'icon': _r.get('icon'), 'num': 1},
            'msg': '兑换成功', 'exchangeCurrencyCount': 9999, 'currencyVersion': 0,
            'dataVer': next_dataver()}, 'rand_t': time.time()}), \
            '★ 珍品阁兑换（发 %s）' % (_r.get('name') if _r else '空')
    if path.endswith('/api/v5/get_activity_list') or '/api/v5/get_activity_list/' in path:
        # `get_activity_list/{type}`（`HttpManager:getEventList` :1198）——**红点/事件**用。
        # 它的响应被当作 `showList` 传进 `ActionLayer:afterGetList(activities, showList)`，
        # 里面读 `showList.list`（:1256 `getIsShow(action, showList.list)`）⇒ 要给 **对象带 list**。
        # ★ 真正渲染活动列表的是 `get_spring_festival_list`（见下）。
        return enc_session({'errcode': 0, 'data': {'list': [], 'dataVer': next_dataver()},
                            'rand_t': time.time()}), '★ 活动红点列表（list 空表）'
    # ★★ 活动「上架」清单 —— `name` 必须**逐字命中** `funcTab` 的键（共 **96** 个可选，
    #   用 `work/tmp_actnames.py` 可以把她那份名单全打出来）。
    #   放一个进来 = 玩家在活动面板能点进那个界面；接口没做好就点进去是空的/弹提示。
    #   下面这些的接口都已由 `fz_api/activities.py` 等服务端模块实现（内容取她自己的表）。
    #
    # ⚠️ 这一段**必须放在 `get_spring_festival_list` 那个 if 之外**：
    #   下面的 `get_spring_festival_status` 块也要用它回查 `activity_id`/`name`，
    #   而 Python 里一旦在该函数内赋值 `_all`，它就是**函数局部名** ——
    #   若状态请求先到（list 块没执行），引用它会 `UnboundLocalError`
    #   （`cannot access local variable '_all'`，实测踩到）。
    _all = [
        (1, 'signin', '签到活动', 86400, '每日 0 点刷新', '每日签到可领取奖励'),
        (2, 'growth', '大侠的成长之路', 604800, '长期开放', '完成成长目标领取奖励'),
        (3, 'sanyou', '江湖三友', 604800, '长期开放', '江湖三友，投票有礼'),
        (4, 'zhenpinge', '江湖珍品阁', 604800, '长期开放', '用珍品劵兑换珍稀奖励'),
        (5, 'duobao', '江湖夺宝', 604800, '长期开放', '珍宝玉石，一掷千金'),
        (6, 'mingwulu', '江湖名武录', 604800, '长期开放', '名武录抽奖与兑换'),
        # (7, 'mingrenlu', '江湖名人录', ...)             ← 2026-10-03 老板裁定下架
        # (8, 'cangjingge', '藏经阁', ...)                ← 2026-10-03 老板裁定下架（修了两层仍不稳，直接去掉）
        # (9, 'dicang', '地仓府库', ...)                  ← 2026-10-03 老板裁定下架（探索状态显示错乱）
        (10, 'lixian', '限时历练', 604800, '长期开放', '限时历练任务与奖励'),
        (11, 'danqingge', '丹青阁', 604800, '长期开放', '丹青妙笔，兑换珍品'),
        (12, 'daily', '每日任务', 86400, '每日 0 点刷新', '完成每日任务领取奖励'),
        # ★ 注意：「醉仙秘市」**不是醉仙楼** —— `ActionLayer.lua:1062` 把它派给
        #   `SkillResExchangePresenter`（走路去找商人，落点见 `misc_extra` 的显式映射表）。
        #   真正的喝场叫「**举杯共饮**」，见下面第 17 项。
        (13, 'zuixian', '醉仙秘市', 604800, '长期开放', '醉仙楼秘市，前往商人处兑换'),
        # (14, 'xiangnang', '香囊密阁', ...)              ← 2026-10-03 老板裁定下架
        (15, 'nianshou', '驱赶年兽', 604800, '长期开放', '合力驱赶年兽领奖励'),
        # ★ 老板 2026-09-28 问「拳脚商城在哪」⇒ 它**不在主商城**，是活动面板里的
        #   「**通武积市**」（`ActionLayer.lua:997` → `FistFootShopPresenter`）。
        #   名字已在她的 `funcTab` 与 `ManageActionByName` 里（dispatch 完整），
        #   但**从没上架** ⇒ 玩家永远看不到入口。这里补上。
        (16, 'tongwujishi', '通武积市', 604800, '长期开放', '元宝兑换固身元气与特性见解'),
        # ★★ 老板 2026-09-28 说「没找到醉仙楼」。
        #   纠正我自己上一条的错误说法：活动面板里 **`醉仙秘市` 不是醉仙楼** ——
        #   `ActionLayer.lua:1062` 把「醉仙秘市」派给 `SkillResExchangePresenter`
        #   （**走路去找商人**，所以点它会跑到财神商会）。
        #   真正的喝场（醉仙楼）在 `ActionLayer.lua:825`：
        #       ["举杯共饮"] = function(...) → DrinkMorePresenters
        #   而它**从来没上架** ⇒ 玩家在活动面板里根本找不到。
        #   服务端 `activities.py` 的 `toast_qian`（共饮）早就实现了，
        #   也是我这轮加"醉仙武意 +60/次"的地方 —— 现在把它摆出来。
        (17, 'jiubeigongyin', '举杯共饮', 604800, '长期开放', '醉仙楼共饮，得醉仙武意'),
        # ★★ 老板 2026-09-28：「类似这样的过期的，但是资源库有的，也都展示出来」
        #   下面 16 个是 `work/tmp_activity_audit.py` 全量过完 96 个活动后筛出来的：
        #   **客户端 funcTab 有、服务端接口全部"真实现"（非占位）、且尚未上架**。
        #   它们的原版场次多数已过期（2021~2025），但资源库（她自己的表 + 我方模块）
        #   都在 ⇒ 按老板要求一并摆出来。
        # (18, 'chunfen', '春分风筝活动', ...)            ← 2026-10-03 老板裁定下架
        # (19, 'sailongzhou', '赛龙舟活动', ...)          ← 2026-10-03 老板裁定下架
        # (20, 'chongzhi_jifen', '充值积分兑换', ...)      ← 2026-10-03 老板裁定下架
        # ★ 2026-09-29 老板：「活动里面点不开的就算了，去掉吧」
        #   实据：这三个点开是**空的** —— 服务端 `get_shop_info` 返回结构完整、18 件货，
        #   但服务端日志里**从没有客户端发来的该请求** ⇒ 请求没发出去
        #   （`AnniversaryCelebrationConversionLayer.lua:225` 的
        #    `if actionId == nil then return end` 会让整条链静默中止）。
        #   老板裁定：不查了，直接下架。**服务端 handler 保留**（不删代码，只不上架）。
        #   ⚠️ 上面第 20 项「充值积分兑换」用的是**同一个 presenter**，
        #      理论上同病；老板没报它，暂时留着 —— 若也点开是空的，说一声一起去掉。
        # (21, 'zhounianqing_jifen', '周年庆积分兑换', ...)   ← 已下架
        # (22, 'wudaoqiritan', '武道七日谈', ...)             ← 已下架
        # (23, 'libao_duihuan', '礼包兑换', ...)          ← 2026-10-03 客户反馈下架
        (24, 'jianghu_huanwujie', '江湖换物节', 604800, '长期开放', '江湖好运来，以物换物'),
        # (25, 'huizitc', '汇字天成', ...)                    ← 已下架
        # (26, 'guanzhu_xieli', '馆主的谢礼', ...)        ← 2026-10-03 老板裁定下架
        # (27, 'baoge_shiqie', '宝阁失窃', ...)           ← 2026-10-03 老板裁定下架
        # (28, 'haoli_heguosui', '豪礼贺国岁', ...)       ← 2026-10-03 客户反馈下架
        (29, 'tianyuanqihe', '天缘奇盒', 604800, '长期开放', '自选DIY随机礼包'),
        (30, 'qiri_denglu', '七日登录', 604800, '长期开放', '七日登录领奖'),
        # ★ 2026-09-29 老板：截图「梨园艺馆」点「领取」提示没资源 ⇒「把这些都删掉吧，省事」。
        #   我核过发货数据：`get_login_reward` 的 reward 号在 **shoplist 键**与
        #   **9 张物品表**两条通道**都合法**，所以没能定位到确切根因
        #   （疑似"名士之约/豪侠之约未购买 ⇒ 该页未解锁"那段业务，我们没实现购买）。
        #   老板裁定不追了，直接下架。**服务端 handler 保留**（只不上架）。
        # (31, 'qingyun_baoge', '卿云宝阁', ...)   ← 已下架（同 presenter/同 payload）
        # (32, 'liyi_yiguan', '梨园艺馆', ...)     ← 已下架
        # (33, 'guanyingtang_tequan', '观影堂特权加送', ...) ← 2026-10-03 客户反馈下架
    ]
    if 'get_spring_festival_list' in path:
        # ★★ 谁提供活动列表：**`ActionLayer:show`（:1149-1156）调的是 `getSpringFestivalList`
        #    ⇒ 也就是 `get_spring_festival_list`**，不是 `get_activity_list`！
        # ★ `initActionList(data)` → `for k,action in pairs(list)` 把**响应里的 data 本身**
        #   当活动数组用 ⇒ 必须是 **JSON 数组**（回 `{"list":[]}` 会让她遍历到数字，
        #   报 `attempt to index local 'action' (a number value)`）。
        # ★ 活动行字段（`ActionLayer:createOneRow` :1318-1356）：
        #     name(标题) / time(剩余时间文本) / desc / gift / remain_time(秒) / status=1 / is_open=1
        #   `name` 必须命中她的 `funcTab` 键（共 96 个可选），点进去才有对应界面。
        # ★★ 每个活动必须带 `activity_id`！
        #   `ActionLayer` 点击行（:1281-1287）按名字分支：
        #     if ManageActionByName[action.name]      -> func(action.activity_id, actionRule)
        #     elseif 天缘奇盒/江湖珍品阁               -> func(action.activity_id, action.id, actionRule)
        #     else                                    -> func(action.id, actionRule)
        #   「江湖珍品阁」走第二支 ⇒ `JiangHuZhenPinGePresenters:setActionId(activity_id)`
        #   ⇒ `JiangHuZhenPinGe.lua:29` 调 `HttpManager:getZhenPinGeLotteryList(activity_id)`
        #   ⇒ `HttpManager.lua:3385` 拼 `"get_zhenpinge_lottery_list/"..activity_id`
        #   **activity_id 为 nil 就 attempt to concatenate，面板根本弹不出来**（已实测）。
        #   另外 :412 判断 `activity_id == "jianghumingwu"` 走**旧**珍品阁，所以这里用别的值。
        # ★★ 2026-10-21：**官方优先**。官方一次给 19 个活动、字段齐全
        #   （`activity_id/remain_time/time/status/is_open` 全有），
        #   比下面这份手写 16 项更准、更全，且**带真实起止时间**。
        _official_acts = _official_activity_list()
        if _official_acts is not None:
            return enc_session({'errcode': 0, 'data': _official_acts, 'rand_t': time.time()}), \
                '★ 活动列表（官方内容层，%d 个）' % len(_official_acts)
        _acts = [{'id': i, 'activity_id': aid, 'name': nm, 'status': 1, 'is_open': 1,
                  'remain_time': rt, 'time': tm, 'desc': ds, 'gift': ''}
                 for (i, aid, nm, rt, tm, ds) in _all]
        return enc_session({'errcode': 0, 'data': _acts, 'rand_t': time.time()}), \
            '★ 活动列表（%d 个，name 全部命中 funcTab）' % len(_acts)
    if '/api/v5/get_spring_festival_status' in path:
        # 点活动后 `ActionLayer` 会调 `getNewYearFestivalState(action.id)`（:1276）：
        #   `if data.is_open == 1 and data.status == 1 then` 才进对应界面
        #   ⇒ 必须给这两个数字（不是数组！）
        #
        # ★★ 老板 2026-09-28 报「醉仙秘市进去是财神商会，而且提示达到限购条件」。
        #   根因：`ActionLayer.lua:1079` 是 `layer:setActionId(data.activity_id)`
        #   —— 传下去的是**这个应答里的 `activity_id`**；而这里原来**没给**，
        #   于是 `get_merchant_event_info` 收到空 activityId，
        #   `misc_extra._ep_merchant_event_info` 只能按散列**乱挑一个商人**
        #   （固定落到 `25cyshopcaishen` 财神商会）⇒ 位置错 + 限购是那家店的。
        #   ⇒ 这里必须把**活动名与 activity_id** 一起回给客户端。
        #   URL 形如 `get_spring_festival_status/<id>`，用 id 回查 `_all` 清单。
        _st_id = ''
        try:
            _st_id = path.split('get_spring_festival_status', 1)[1].strip('/').split('?')[0]
        except Exception:                       # noqa: BLE001
            _st_id = ''
        _st_name, _st_key = '', ''
        _st_full = {}
        # ★ 先在**官方**清单里查（活动列表已改用官方数据，id 是官方的 32/14/19…），
        #   查不到再回退到本地那份手写清单。
        for _a in (_official_activity_list() or []):
            if str(_a.get('id')) == str(_st_id):
                _st_name, _st_key = _a.get('name') or '', _a.get('activity_id') or ''
                _st_full = _a
                break
        if not _st_name:
            for _i, _k, _n, _rt, _tm, _ds in _all:
                if str(_i) == str(_st_id):
                    _st_name, _st_key = _n, _k
                    break
        # ★★ 2026-10-21：**活动详情用官方数据**。
        #   官方 `get_spring_festival_list` 每条都带 `detail_desc`（规则正文，数组）
        #   与真实 `start`/`end`（字符串 "YYYY-MM-DD HH:MM:SS"）。
        #   我们原来回 `detail_desc: []` + `now±30d` ⇒ 活动面板里规则是空的、
        #   时间也全是假的。这里把官方那份原样透传（客户端 `ActionLayer` 会
        #   把 `#start#`/`#end#` 替换成时间后显示）。
        if _st_full:
            _data = dict(_st_full)

            def _ti(v, d=1):
                try:
                    return int(float(v))
                except (TypeError, ValueError):
                    return d

            def _ts(v):
                """官方 `start`/`end` 是**字符串** "YYYY-MM-DD HH:MM:SS"，必须转成秒。

                ★ 客户端 `Helper:getTimeStrCNFormat(t)` 直接 `os.date("*t", t)` ——
                  `t` 必须是**数字**。传字符串会让 `os.date` 报错，
                  表现就是「点活动没反应 / 面板打不开」（2026-10-21 实测）。
                  另外 `detail_desc` 里的 `#start#`/`#end#` 会被替换成这个格式化结果。
                """
                if isinstance(v, (int, float)):
                    return int(v)
                s = ('' if v is None else str(v)).strip()
                for fmt in ('%Y-%m-%d %H:%M:%S', '%Y-%m-%d', '%Y%m%d%H%M%S'):
                    try:
                        return int(time.mktime(time.strptime(s, fmt)))
                    except (ValueError, TypeError):
                        continue
                return 0

            _data.update({
                'is_open': _ti(_st_full.get('is_open'), 1),
                'status': _ti(_st_full.get('status'), 1),
                'start': _ts(_st_full.get('start')),
                'end': _ts(_st_full.get('end')),
                'id': int(_st_id) if str(_st_id).isdigit() else _st_full.get('id', 0),
                'dataVer': next_dataver(),
            })
            return enc_session({'errcode': 0, 'data': _data, 'rand_t': time.time()}), \
                '★ 活动详情（官方：%s / %s，规则 %d 段，%s → %s）' \
                % (_st_name or '?', _st_key or '?',
                   len(_st_full.get('detail_desc') or []),
                   _st_full.get('start') or '?', _st_full.get('end') or '?')
        return enc_session({'errcode': 0, 'data': {
            'is_open': 1, 'status': 1,
            'id': int(_st_id) if str(_st_id).isdigit() else 0,
            'activity_id': _st_key, 'name': _st_name,
            'detail_desc': [],
            'start': int(time.time()) - 86400 * 30,
            'end': int(time.time()) + 86400 * 30,
            'dataVer': next_dataver()},
            'rand_t': time.time()}), \
            '★ 活动开关状态（回退：无官方数据；id=%s → %s / %s）' \
            % (_st_id or '?', _st_name or '?', _st_key or '?')
    if path.endswith('/api/v5/get_sign_list') or 'get_sign_list' in path:
        # ★★ 签到（`SignInLayer.lua`）契约 —— `data` 就是她的 `__markData`：
        #   beginDate(YYYYMMDD，必须 ≤ 今天，否则 getMarkMap 直接 return、面板空)
        #   endDate / seasonId / createDate(账户创建日，比格子日期新 ⇒ 格子变灰禁用)
        #   signedList(已签到日期数组) / historySignCount / prizeId / prizeList / yuanbao(补签价)
        #   `LoadingBar:setPercent(historySignCount/prizeId*100)`、文本 `historySignCount.."/"..prizeId`
        #   `createMarkPanel` 会克隆 **49 个**格子（7x7），markState: 0未签/1已签/2可补签
        _today = time.strftime('%Y%m%d', time.localtime())
        # ★★ 2026-10-21：**官方赛季优先**。官方 `get_sign_list` 实测给的是
        #   beginDate=20261021 / endDate=20261208 / seasonId=75 / prizeId=15 / yuanbao=20
        #   —— 原先我们用的是"今天-6 天滚动 + seasonId=1"，窗口会一直滑、
        #   与官方赛季对不上。`signedList`/`historySignCount` 是**账号维度**的，
        #   官方那份是给新号的空值 ⇒ 仍然用我们自己的 `_sign_load()`。
        _off_sign = _official_sign() or {}
        _begin = _off_sign.get('beginDate') or \
            time.strftime('%Y%m%d', time.localtime(time.time() - 6 * 86400))
        _end = _off_sign.get('endDate') or \
            time.strftime('%Y%m%d', time.localtime(time.time() + 42 * 86400))
        _season = _off_sign.get('seasonId', 1)
        _resign_yb = _off_sign.get('yuanbao', 20)
        _signed = _sign_load()
        _sp = _sign_prize_load()
        # ★ 2026-11-25（接口审计 F-03）：prizeId 以前恒为 15，领完仍回 15
        #   ⇒ 15>=15 反复可领。现在回“下一个未领档位”，已领档位落盘。
        _prize_id = _sign_next_prize(len(_signed), _sp.get('claimed'))
        return enc_session({'errcode': 0, 'data': {
            'beginDate': _begin, 'endDate': _end, 'seasonId': _season,
            'createDate': _off_sign.get('createDate') or '19700101',
            'yuanbao': _resign_yb,
            'signedList': _signed, 'historySignCount': len(_signed),
            'prizeId': _prize_id, 'prizeList': [], 'dataVer': next_dataver()},
            'rand_t': time.time()}), \
            '★ 签到数据（%s 赛季 %s，beginDate=%s 已签 %d 天）' \
            % ('官方' if _off_sign else '本地', _season, _begin, len(_signed))
    if 'get_sign_prize' in path:
        # `SignInLayer:httpForDateMark`（:662-690）读 data.yinpiao / data.yuanbao / data.daily_point
        #   ★ 家园已开（homeland_open == 1）时 **必定** 读 data.yinpiao：
        #     `PopText("获得银票 +"..data.yinpiao)` —— 少这个字段就
        #     "attempt to concatenate field 'yinpiao' (a nil value)"（已实测）。
        _plain = _decode_client_body(body) or ''
        _m = re.search(r'"date"\s*:\s*"?(\d{8})', _plain) or \
            re.search(r'(\d{8})', _plain)
        _date = _m.group(1) if _m else ''
        _today = time.strftime('%Y%m%d', time.localtime())
        if not _date:
            return enc_session({'errcode': 1, 'errmsg': '签到日期无效',
                                'rand_t': time.time()}), '★ 签到被拒：缺日期'
        if _date in _sign_load():
            return enc_session({'errcode': 1, 'errmsg': '该日期已经签到',
                                'rand_t': time.time()}), '★ 签到被拒：%s 已签' % _date
        # ★ 2026-11-25（接口审计 F-06）：补签要扣 20 元宝；签到银票真入钱包。
        _cost = 20 if _date < _today else 0
        try:
            import fz_api as _fz
            import fz_api.items_currency as _ic
            _ctx = _fz.Ctx(path, headers, body, {
                'enc_session': enc_session, 'decode_body': _decode_client_body,
                'next_dataver': next_dataver, 'log': log, 'here': HERE})
            if _cost:
                if _ic.get_currency(_ctx, 'yuanbao') < _cost:
                    return enc_session({'errcode': 1, 'errmsg': '元宝不足，补签需要20元宝',
                                        'rand_t': time.time()}), \
                        '★ 补签被拒：元宝不足（需 %d）' % _cost
                if _ic.add_currency(_ctx, 'yuanbao', -_cost) is None:
                    return enc_session({'errcode': 1, 'errmsg': '元宝不足',
                                        'rand_t': time.time()}), '★ 补签扣款失败'
            _ic.add_currency(_ctx, 'yinpiao', 10)
        except Exception as _e:                     # noqa: BLE001
            log('签到钱包入账/补签扣款失败（继续落日期）：%s' % _e)
        _sign_add(_date)
        log('签到落盘：%s（累计 %d 天，补签扣款 %d）'
            % (_date, len(_sign_load()), _cost))
        return enc_session({'errcode': 0, 'data': {
            'yinpiao': 10, 'yuanbao': 0, 'daily_point': 0, 'dataVer': next_dataver()},
            'rand_t': time.time()}), '★ 签到领奖（银票 +10，补签扣 %d）' % _cost
    if 'get_sign_history_prize' in path:
        # `SignInLayer:getPrizeReward`（:800）只看 errcode；请求体带
        # `{trans_id, prize_id}`。以前无条件 errcode=0、不落已领档位 ⇒ 可无限领。
        _plain = _decode_client_body(body) or ''
        _pm = re.search(r'"prize_id"\s*:\s*(\d+)', _plain)
        _txm = re.search(r'"trans_id"\s*:\s*"?([^",}\s]+)', _plain)
        _tx = _txm.group(1) if _txm else ''
        _history = len(_sign_load())
        _sp = _sign_prize_load()
        _prize = int(_pm.group(1)) if _pm else _sign_next_prize(
            _history, _sp.get('claimed'))
        _claimed = [int(x) for x in (_sp.get('claimed') or []) if str(x).isdigit()]
        # 同一 trans_id 重试：已成功过就回成功（客户端只认 errcode）。
        if _tx and str((_sp.get('tx') or {}).get(_tx)) == str(_prize):
            return enc_session({'errcode': 0, 'data': {
                'yinpiao': 0, 'yuanbao': 0, 'dataVer': next_dataver()},
                'rand_t': time.time()}), '★ 累计签到领奖（trans_id 重试，幂等）'
        if _prize not in SIGN_PRIZE_TIERS:
            return enc_session({'errcode': 1, 'errmsg': '累计奖励档位无效',
                                'rand_t': time.time()}), \
                '★ 累计签到领奖被拒：prize_id=%s 不在 %s' % (_prize, SIGN_PRIZE_TIERS)
        if _prize in _claimed:
            return enc_session({'errcode': 1, 'errmsg': '该累计奖励已经领取',
                                'rand_t': time.time()}), \
                '★ 累计签到领奖被拒：%d 已领' % _prize
        if _history < _prize:
            return enc_session({'errcode': 1, 'errmsg': '累计签到天数不足',
                                'rand_t': time.time()}), \
                '★ 累计签到领奖被拒：已签 %d < %d' % (_history, _prize)
        _claimed.append(_prize)
        _sp['claimed'] = sorted(set(_claimed))
        if _tx:
            _sp.setdefault('tx', {})[_tx] = _prize
            if len(_sp['tx']) > 200:
                for _old in list(_sp['tx'])[:-200]:
                    _sp['tx'].pop(_old, None)
        _sign_prize_save(_sp)
        return enc_session({'errcode': 0, 'data': {
            'yinpiao': 0, 'yuanbao': 0, 'dataVer': next_dataver()},
            'rand_t': time.time()}), '★ 累计签到领奖（第 %d 天档）' % _prize
    if 'get_growth_info' in path:
        # `DaXiaChenZhangZhiLuLayer:showLayer`（:970-1008）：
        #   data.homeland.servants -> 家园仆人（`{job, num}`），可空
        #   data.lunjian           -> 论剑排名（**数字**）
        #   ★ `lunjianRanking <= ranking`（:258）—— 这里少给就
        #     "attempt to compare nil with number"（已实测）。
        #   成就条件里论剑那档 `arg1 = 10`，所以给 10 就有一条能达成。
        # ★ 另外 `actionTime` 会 `Helper:date("%Y", tonumber(data.start))`
        #   （`Helper.lua:1383` 断言 time 必须是 number）⇒ 见上面 get_spring_festival_status 已补 start/end。
        return enc_session({'errcode': 0, 'data': {
            'homeland': {'servants': []}, 'lunjian': 10,
            'dataVer': next_dataver()}, 'rand_t': time.time()}), '★ 大侠成长之路（仆从空/论剑第10）'
    if 'get_jhsanyou_list' in path:
        # `JiangHuSanYouLayer:createPanel`（:83-88）：
        #   data.list 每项 = {id, rq, tp}，`id` 必须是
        #   `res/script/others/threefriends.lua` `["Sheet1"]` 的**键**（`npc001` 这种）；
        #   `rq`/`tp` 直接进 `setString` ⇒ **给字符串**。
        #   data.canVote == 1 才能投票（0 会弹"你今天已经投了20票"）。
        _tf = load_template('api_v5_threefriends') or []
        _list = []
        for i, n in enumerate(_tf[:6]):
            _list.append({'id': n['id'], 'rq': str(1800 - i * 137), 'tp': str(320 - i * 21)})
        return enc_session({'errcode': 0, 'data': {
            'list': _list, 'canVote': 1, 'dataVer': next_dataver()},
            'rand_t': time.time()}), '★ 江湖三友（%d 个候选，可投票）' % len(_list)
    if 'vote_to_jhsanyou' in path:
        return enc_session({'errcode': 0, 'data': {'canVote': 1, 'dataVer': next_dataver()},
                            'rand_t': time.time()}), '★ 江湖三友投票'
    if 'festival' in path:
        # 其余节庆接口：给空表（结构对就行）
        return enc_session({'errcode': 0, 'data': {'list': [], 'dataVer': next_dataver()},
                            'rand_t': time.time()}), '★ 节庆（空表）'
    if path.endswith('/api/v5/get_devote_point'):
        # `TeacherLayer:refreshGongXian`（:441-454）会拼 "『师门贡献点』"..tonumber(data.dev_point)
        # ⇒ 必须有数字 dev_point，否则 attempt to concatenate a nil value、师门面板直接不显示
        # ★ 第十一轮第二段起**真账已由 `fz_api/content_fill.py` 接管**
        #   （`gongxiandian` 走 `items_currency` 的唯一钱袋，与 `map_shop` 声望商人同键）。
        #   这里只是模块没加载时的兜底：读同一个钱包，不能再回 0。
        _dp = _purse_currency('gongxiandian', 0, headers)
        return enc_session({'errcode': 0, 'data': {'dev_point': _dp, 'has_reward': 'Y',
                                                   'dataVer': next_dataver()},
                            'rand_t': time.time()}), '★ 师门贡献点（钱包兜底 %d）' % _dp
    # ------------------------------------------------------------------
    # 家园（HomelandModel / 地图脚本动作「家园开启」）
    # ------------------------------------------------------------------
    if path.endswith('/api/v5/get_home_switch'):
        # `HomelandModule.lua:489 ["家园开启"]` 调它；errcode==0 即视为开启成功，
        # 会读 `data.yinpiao`（>0 就弹"你获得了N银票"）。
        # ★ 真机上「家园开启」是**地图里的一段脚本动作**（扬州尤三的家园引导），
        #   所以这个接口补好只是"她调了就能过"，还要走到那个 NPC 才触发。
        # ★★ 2026-10-24：**成功即记账**。客户端 `HomelandModule` 的这个分支只做
        #   PopText / 执行 successStr，从来**不回写**「家园引导」标记 ⇒ 玩家走完尤三
        #   引导，下次登录 `jiayuantch` 仍是 false ⇒ 家园用不了（用户反馈的
        #   "前置任务完成不能正确激活家园系统"）。
        #   这里把"开启过"落到服务端账本，登录时据此放行，不再依赖客户端上传的标记。
        # ★★ 2026-11-08（已确认复现）：只有 `jy_open_state` 还不够 ——
        #   GM「快速完成家园引导」/正常引导在**当前会话**里只改了客户端全局开关，
        #   而其他读取角色档的地方仍可能看到 `家园引导=1`。成功时直接把
        #   **角色档** `_inherit_flags["家园引导"]` 写成 2，重登/换端都稳定开放。
        _mark_home_guide_done(headers)
        try:
            import fz_api.role_data as _RD2
            _hu = str((_RD2.current_role(headers) or {}).get('userid')
                      or _RD2.uid(headers) or PRIVATE_USERID)
            _hp = _scoped_path('jy_open_state.json')
            _hd = {}
            if os.path.exists(_hp):
                with open(_hp, encoding='utf-8') as _f:
                    _hd = json.load(_f)
            if not isinstance(_hd, dict):
                _hd = {}
            _now = int(time.time())
            _keys = [_hu]
            try:
                import fz_api.identity as _ID
                _rid = _ID.active_role_id(headers)
                if _rid and _rid not in ('', 'empty', 'legacy'):
                    _keys.append('role:' + _rid)
                _keys.append('account:' + _ID.account_id(headers))
            except Exception:                      # noqa: BLE001
                pass
            _changed = False
            for _k in _keys:
                if _k and not _hd.get(_k):
                    _hd[_k] = _now
                    _changed = True
            if _changed:
                with open(_hp, 'w', encoding='utf-8') as _f:
                    json.dump(_hd, _f, ensure_ascii=False)
                log('[家园] 家园开启记账：keys=%s（之后登录直接放行）' % ','.join(_keys))
        except Exception as _e:                    # noqa: BLE001
            log('[家园] 开启记账失败（不影响本次应答）：%s' % _e)
        return enc_session({'errcode': 0, 'data': {'yinpiao': 0, 'dataVer': next_dataver()},
                            'rand_t': time.time()}), '★ 家园开启（get_home_switch，已记账）'
    if path.endswith('/api/v5/get_common_fuben'):
        # ★★★ 城市地图里「哪些房间是玩家的家」—— **这就是家门口**。
        #   `HomelandModule:entryCommonMap`（:752-770）在进入住宅区（fb301/302/303/304）时调它，
        #   拿到的 `data.usermap` 交给 `changeMapInfo`（:777-821）：
        #       for index, roomInfo in pairs(data.usermap) do
        #           for mRoomId, mRoomInfo in pairs(rooms) do
        #               if mRoomInfo.flag and mRoomInfo.flag == roomInfo.dpId then
        #                   room = Helper:tableCover(map:getRoomById(mRoomId), roomInfo)
        #   ⇒ 城市房间**只要挂上 `mid` + `uid`**，走进去就会
        #     `MapLayer:enterOldMapRoom`（:1516）→ `entryUserRoom(toRoom.mid, toRoom.uid)`
        #     （:2131）→ `UserMap:getUserMap` → 进自己家。
        #   ★ 我们以前走宽容兜底 ⇒ `usermap` 为空 ⇒ `changeMapInfo` 直接 return
        #     ⇒ 城里的地皮房永远显示「一块宽阔的土地，尚未开发。」，也没有"家门口"入口
        #     （老板问的「从大街回来之后没有家门口了」就是这个）。
        #   房间键 `flag` 是她地图资源里写好的（fb301 有 272 个房间带 flag=dpId）。
        _plain = _decode_client_body(body) or ''
        _m = re.search(r'fbId["\']?\s*[:=]\s*["\']?([A-Za-z0-9_]+)', _plain)
        _fb = _m.group(1) if _m else 'fb10'
        _uid = headers.get('userid') or ''
        _fq_id = _home_fq()
        # ★★ 2026-10-25（「搬到新地出门后没有家门」）：宅院必须登记在**玩家当前实际
        #   所住地皮**（homeland_land_state.on_land，move_home_land 写）——
        #   以前用房契模板的默认地皮（yangzhou151→扬州），搬去苏州后 fb302 的房间
        #   flag 永远对不上 ⇒ 新地皮上没有家、出门回不去。
        try:
            with open(_scoped_path('homeland_land_state.json'), encoding='utf-8') as _f:
                _ls_dp = str(((json.load(_f) or {}).get('on_land') or {}).get('dpId') or '')
            if _ls_dp:
                _fq_id = _ls_dp
        except Exception:                           # noqa: BLE001
            pass
        _mid = _sticky_home_mid(_fq_id)
        _dp = {v['dpId']: v for v in homeland._tables()['dp'].values()
               if v.get('dpId')} if homeland else {}
        _info = _dp.get(_fq_id) or {}
        _usermap = {}
        _dp_room = _info.get('dpRoomId') or ''
        _usermap['1'] = {
            'dpId': _fq_id,
            'dpRoomId': _dp_room,
            'mid': _mid,
            'uid': _uid,
            'name': _home_name(_fq_id),
            'desc': '这是%s的宅院，位于%s。' % (_home_name(_fq_id), _homeland_address(_fq_id)),
            'entryRoom': 'fb320_01',
        }
        log('公共地图 %s：登记老板的宅院 dpId=%s（房间 flag 匹配）mid=%d' % (_fb, _fq_id, _mid))
        return enc_session({'errcode': 0, 'data': {'usermap': _usermap, 'fbId': _fb,
                                                   'dataVer': next_dataver()},
                            'rand_t': time.time()}), \
            '★ 公共地图玩家宅院表（%s → %s，含 mid/uid 可进入）' % (_fb, _fq_id)
    # ------------------------------------------------------------------
    # 家园「房屋管理」：查看房契 / 改名 / 升级 / 管家门客
    # ------------------------------------------------------------------
    if 'get_homeland_cost' in path:
        # `FangQiModel:viewFangQi`（:141-237）—— 房契信息面板，读：
        #   data.servants_pay -> `for cost_unit,cost in pairs(ser_pay)`（**必须是表**）
        #   data.land_pay.daily / data.land_pay.total
        # ★ 少了 `servants_pay` 就 `pairs(nil)` ⇒ 报错被吞 ⇒ **点【查看】就卡死**（她面板的"查看"按钮）。
        #
        # ★★ 以前这里回的是写死的空表 ⇒ 面板永远显示「仆役薪资：」后面什么都没有、
        #    地税永远是 0。现在按**她自己的口径**算：
        #    * 仆役薪资：`RoomAffairLayer:169-190` 是从「府务」事务里按
        #      `affair_val.pay_unit` 汇总 `affair.cost`。这里照同一口径，
        #      把**未支付**的发薪事务（affair_id 3/4）按货币单位求和。
        #    * 地税：`房屋地皮[dpId].cost`（元宝/天，她自己那张表）；
        #      欠费总额 = 欠费天数 × 日单价，欠费天数取地税事务（affair_id 2）的 `pay_time`。
        _fq_cc = _home_fq()
        _servants_pay = {}
        _land_pay = {'daily': 0, 'total': 0}
        try:
            with open(_scoped_path('homeland_home_state.json'), encoding='utf-8') as _f:
                _hs = json.load(_f)
        except Exception:                       # noqa: BLE001
            _hs = {}
        _now_cc = time.time()
        for _home_cc in (_hs.get('homes') or {}).values():
            if not isinstance(_home_cc, dict):
                continue
            for _a_cc in (_home_cc.get('affairs') or []):
                if not isinstance(_a_cc, dict):
                    continue
                _av_cc = _a_cc.get('affair_val') or {}
                _aid = 0
                try:
                    _aid = int(float(_a_cc.get('affair_id') or 0))
                except (TypeError, ValueError):
                    _aid = 0
                _days_cc = 1
                try:
                    _days_cc = max(1, int((_now_cc - float(_av_cc.get('pay_time') or _now_cc)) // 86400))
                except (TypeError, ValueError):
                    _days_cc = 1
                _unit_cc = str(_av_cc.get('pay_unit') or 'yinpiao')
                _base_cc = 0
                try:
                    _base_cc = int(float(_av_cc.get('pay_base') or 0))
                except (TypeError, ValueError):
                    _base_cc = 0
                if _aid in (3, 4):              # 仆人/门客发薪
                    _servants_pay[_unit_cc] = _servants_pay.get(_unit_cc, 0) + _base_cc * _days_cc
                elif _aid == 2:                 # 地税：日单价 + 欠费总额
                    _land_pay['daily'] = _base_cc
                    _land_pay['total'] = _base_cc * _days_cc
        if not _land_pay['daily'] and homeland:
            # 没有地税事务时退回她 `房屋地皮` 表的 `cost`（元宝/天）
            for _v_cc in homeland._tables()['dp'].values():
                if _v_cc.get('dpId') == _fq_cc:
                    try:
                        _land_pay['daily'] = int(float(_v_cc.get('cost') or 0))
                    except (TypeError, ValueError):
                        _land_pay['daily'] = 0
                    break
        log('房契开销：仆役 %s / 地税 %s' % (_servants_pay or '{}', _land_pay))
        return enc_session({'errcode': 0, 'data': {
            'servants_pay': _servants_pay, 'land_pay': _land_pay,
            'dataVer': next_dataver()}, 'rand_t': time.time()}), \
            '★ 家园每日开销（房契面板：仆役 %d 项 / 地税 %d 元宝每天）' \
            % (len(_servants_pay), _land_pay['daily'])
    if path.endswith('/api/v5/get_all_numrsper'):
        # `FangQiModel:fangJianGaiMing`（:112-143）→ 改名面板 `showLayer(data.rnum, data.pnum)`
        _fq = _home_fq()
        return enc_session({'errcode': 0, 'data': {
            # ★ `pnum` 按**当前这个家**数（真账本 `homeland_person_state.json`），
            #   不再数 `homeland_state.employees` 那份旧账的全部人。
            'rnum': _home_roomnum(_fq),
            'pnum': len(_persons_of_mid(_sticky_home_mid())),
            'rmax': 99, 'pmax': 99, 'dataVer': next_dataver()},
            'rand_t': time.time()}), '★ 家园房间数/仆人数（改名面板）'
    if path.endswith('/api/v5/rename_home'):
        # `FangJianGaiMingLayer:182` 改名；成功后她自己 `updateInfo({houseName, isRename=true})`
        _plain = _decode_client_body(body) or ''
        _m = re.search(r'new_name["\']?\s*[:=]\s*["\']?([^"\',}]*)', _plain)
        st = _home_load()
        if _m and _m.group(1).strip():
            _newname = _m.group(1).strip()
            # ★★ 2026-10-21（官方：房契**首次改名免费，之后每次 500 元宝**）：
            #   以前一分不扣，改多少次都免费。
            if st.get('name'):
                try:
                    import fz_api.wallet as _W
                    if _W.spend(headers, 'yuanbao', 500, ref='rename home') is None:
                        return enc_session({'errcode': 1, 'errmsg': '元宝不足，改名需要500元宝。',
                                            'rand_t': time.time()}), '★ 改名被拒：元宝不足（需 500）'
                except Exception as _we:        # noqa: BLE001
                    log('[家园] 改名扣元宝失败（继续）：%s' % _we)
            st['name'] = _newname
            _home_save(st)
            log('家园改名 → %s' % st['name'])
        return enc_session({'errcode': 0, 'data': {'dataVer': next_dataver()},
                            'rand_t': time.time()}), '★ 家园改名（%s）' % st.get('name')
    if path.endswith('/api/v5/upgrande_user_map'):
        # `HouseEnlargeDetailsLayer:112` 升级/扩建：{mid, new_fqId, yinpiao_num}
        #   成功后她把本地 fqId/name/roomnum 覆盖成新房型，并要求重新进入家园。
        _plain = _decode_client_body(body) or ''
        _m = re.search(r'new_fqId["\']?\s*[:=]\s*["\']?([A-Za-z0-9_]+)', _plain)
        st = _home_load()
        if _m and _m.group(1):
            _new_fq = _m.group(1)
            # ★★ 2026-10-21（对照官方攻略）：房型升级必须走**等级链**并扣银票。
            #   官方：普通房屋 →(忠诚150 + 1000银票)→ 简屋 →(750 + 2000/3000)→ 秀筑
            #        →(1800 + 4000)→ 豪宅；16000 档秀筑可再花 1000 + 忠诚1800 升豪宅(柒拾)。
            #   以前只把客户端给的 new_fqId 写盘 —— 可以直接从 1500 的普通房屋
            #   跳到 50000 的特殊豪宅，全程免费。
            _cur_fq = st.get('fqId')
            _tpl = (homeland.find_fq(_cur_fq) or {}) if homeland else {}
            _allow = [x for x in str(_tpl.get('levelid') or '').split(';') if x]
            if _allow and _new_fq not in _allow:
                log('家园升级被拒：%s 不是 %s 的合法下一档' % (_new_fq, _cur_fq))
                return enc_session({'errcode': 1, 'errmsg': '这不是当前房型可以扩建的目标。',
                                    'rand_t': time.time()}), '★ 家园升级被拒（不在 levelid 里）'
            _need_loyal = int(float(_tpl.get('levelloyal') or 0))
            if _need_loyal > 0 and _butler_loyalty() < _need_loyal:
                return enc_session({'errcode': 1,
                                    'errmsg': '管家忠诚度不足，扩建需要%d。' % _need_loyal,
                                    'rand_t': time.time()}), \
                    '★ 家园升级被拒：管家忠诚 %d < %d' % (_butler_loyalty(), _need_loyal)
            _cost = int(float(_tpl.get('levelcost') or 0))
            if _cost > 0:
                try:
                    import fz_api.wallet as _W
                    if _W.spend(headers, 'yinpiao', _cost, ref='upgrade home') is None:
                        return enc_session({'errcode': 1,
                                            'errmsg': '银票不足，扩建需要%d银票。' % _cost,
                                            'rand_t': time.time()}), \
                            '★ 家园升级被拒：银票不足（需 %d）' % _cost
                except Exception as _ue:            # noqa: BLE001
                    log('[家园] 扩建扣银票失败（继续）：%s' % _ue)
            st['fqId'] = _new_fq
            _home_save(st)
            log('家园升级 → %s（%d 房间，扣 %d 银票，需忠诚 %d）'
                % (_new_fq, _home_roomnum(_new_fq), _cost, _need_loyal))
        return enc_session({'errcode': 0, 'data': {'dataVer': next_dataver()},
                            'rand_t': time.time()}), '★ 家园升级（%s）' % st.get('fqId')
    if path.endswith('/api/v5/view_currency_by_type'):
        # `HouseEnlargeDetailsLayer:154` / `GuanJiaModel` 读 `data.number`
        _plain = _decode_client_body(body) or ''
        _m = re.search(r'currency_type["\']?\s*[:=]\s*["\']?([a-zA-Z_]+)', _plain)
        _cur = (_m.group(1) if _m else 'yinpiao')
        # ★ 货币唯一入口：统一钱包（原来读 `homeland_state.currency`）
        return enc_session({'errcode': 0, 'data': {
            'number': _purse_currency(_cur, 0, headers), 'currency_type': _cur,
            'dataVer': next_dataver()}, 'rand_t': time.time()}), '★ 货币数量（%s）' % _cur
    if 'get_employee_list' in path:
        # `GuanJiaModel:initEmployList`（:195-217）：`data.list`，条目 `state == 0` 才是可选
        _parts = [p for p in path.split('/api/v5/get_employee_list/')[-1].split('/') if p]
        _npc = _parts[0] if _parts else 'npc'
        # ★ 这套流程由 `fz_api/homeland_person.py` 实现（它会**存下客户端上传的候选**
        #   并原样回传）。宿主这里只是不可达的兜底，保持与原状一致，避免两份逻辑漂移。
        return enc_session({'errcode': 0, 'data': {
            'list': _hire_list(_npc), 'dataVer': next_dataver()},
            'rand_t': time.time()}), '★ 雇佣候选（%s，兜底模板）' % _npc
    if path.endswith('/api/v5/save_employee_list'):
        # `GuanJiaModel:refresh`（:223-260）：**应答 `data` 本身是数组**（`for i=1,#data`）
        _plain = _decode_client_body(body) or ''
        _npc = 'npc'
        _m = re.search(r'npcId["\']?\s*[:=]\s*["\']?([A-Za-z0-9_]+)', _plain)
        if _m:
            _npc = _m.group(1)
        return enc_session({'errcode': 0, 'data': _hire_list(_npc),
                            'rand_t': time.time()}), '★ 刷新雇佣列表（兜底，数组直出）'
    if path.endswith('/api/v5/add_employee'):
        # ★ 兜底：真流程在 `fz_api.homeland_person._hire`。这里若真被走到，
        #   也必须写**真账本**（`homeland_person_state.json`），不能再造第二本。
        _plain = _decode_client_body(body) or ''
        _m = re.search(r'objId["\']?\s*[:=]\s*["\']?([A-Za-z0-9_]+)', _plain)
        if _m:
            st = _persons_state()
            _mid = str(_sticky_home_mid() or '')
            _oid = _m.group(1)
            if _oid not in [str(e.get('objId') or e.get('rwId'))
                            for e in (st.get('employees') or [])]:
                st['employees'].append({'objId': _oid, 'rwId': _oid,
                                        'jobType': 'guanjia001', 'name': '管家',
                                        'mid': _mid})
            _save_persons_state(st)
            log('雇佣成功 → %s（现在 %d 人）' % (_oid, len(st['employees'])))
        return enc_session({'errcode': 0, 'data': {'dataVer': next_dataver()},
                            'rand_t': time.time()}), '★ 雇佣（add_employee）'
    if path.endswith('/api/v5/delete_employee'):
        _plain = _decode_client_body(body) or ''
        _m = re.search(r'objId["\']?\s*[:=]\s*["\']?([A-Za-z0-9_]+)', _plain)
        if _m:
            st = _persons_state()
            st['employees'] = [e for e in (st.get('employees') or [])
                               if str(e.get('objId') or e.get('rwId')) != _m.group(1)]
            _save_persons_state(st)
        return enc_session({'errcode': 0, 'data': {'dataVer': next_dataver()},
                            'rand_t': time.time()}), '★ 辞退（delete_employee）'
    if path.endswith('/api/v5/get_employee_data') or path.endswith('/api/v5/update_employee_data') \
            or path.endswith('/api/v5/update_employee_extra'):
        return enc_session({'errcode': 0, 'data': {'dataVer': next_dataver()},
                            'rand_t': time.time()}), '★ 管家/门客数据'
    if path.endswith('/api/v5/get_intelligence_data'):
        # `IntelligenceManager:getIntelligenceList`（:218-274）三分支：
        #   errcode 0 = 已购买（回 intelligence_list，面板才有内容）
        #   errcode 1 = 已上传未购买（回 price/currency_type，她弹购买框）
        #   errcode 2 = 未上传（她**自己**从 qingbaoku/qingbaomoban 抽一份，再传上来）
        # ★ 以前走宽容兜底回 `errcode:0` 但**没有 intelligence_list** ⇒
        #   `IntelligencePresenter:create(layer, sys, nil)` ⇒ 面板一片空白（老板看到的那个）。
        _d = _intel_load()
        # ★★ `initIntelligenceData(data)`（`IntelligenceManager.lua:27-37`）**无条件**读
        #    `data.bought_intelligence_list` / `data.bought_technique_list` 并 `ipairs` 它们
        #    ⇒ 少一个就 `third/tableProxy/TableProxy.lua:100 bad argument #1 to 'rawget'
        #      (table expected, got nil)`（已实测）。所以**每个分支都要带这两个空表**。
        _base = {'bought_intelligence_list': _d.get('bought_intelligence_list') or [],
                 'bought_technique_list': _d.get('bought_technique_list') or [],
                 'day': _d['day']}
        if not _d.get('uploaded'):
            return enc_session({'errcode': 2, 'data': _base,
                                'rand_t': time.time()}), '★ 情报：今日未上传（让客户端自己抽）'
        if not _d.get('bought'):
            _base.update({'price': _d.get('price') or 0,
                          'currency_type': _d.get('currency_type') or 1,
                          'intelligence_list': _intel_entries(_d.get('intelligence_list'),
                                                              _d.get('read'))})
            return enc_session({'errcode': 1, 'data': _base, 'rand_t': time.time()}), \
                '★ 情报：已上传待购买（%d 条，%s 碎银）' % (len(_d.get('intelligence_list') or []),
                                                          _d.get('price'))
        _base.update({'intelligence_list': _intel_entries(_d.get('intelligence_list'),
                                                          _d.get('read')),
                      'technique_list': _intel_entries(_d.get('technique_list')
                                                       or _intel_seed_techniques(),
                                                       _d.get('read')),
                      'currency_type': _d.get('currency_type') or 1})
        return enc_session({'errcode': 0, 'data': _base, 'rand_t': time.time()}), \
            '★ 情报：已购买（%d 条）' % len(_d.get('intelligence_list') or [])
    if path.endswith('/api/v5/upload_intelligence_data'):
        _plain = _decode_client_body(body) or ''
        try:
            _p = json.loads(_plain)
        except Exception:                   # noqa: BLE001
            _p = {}

        def _ids(key):
            v = _p.get(key)
            if isinstance(v, list):
                return [x for x in v if isinstance(x, (int, float, str))]
            if isinstance(v, str):
                return [x.strip() for x in v.split(',') if x.strip()]
            return []

        _d = _intel_load()
        _d['uploaded'] = True
        _d['bought'] = False
        _d['intelligence_list'] = _ids('intelligence_list')
        _d['technique_list'] = _ids('technique_list')
        _d['currency_type'] = _p.get('currency_type') or 1
        _d['price'] = _p.get('price') or 0
        _d['read'] = []
        # ★ 她传上来的 technique_list **一定是空的**（4 个模板 technique_open 全 0）
        #   ⇒ 江湖秘辛空白。服务端用她自己那 50 条 type=3 情报补上。
        if not _d['technique_list']:
            _d['technique_list'] = _intel_seed_techniques()
        _intel_save(_d)
        log('情报上传：%d 条情报 + %d 条秘辛，价 %s（货币 %s）'
            % (len(_d['intelligence_list']), len(_d['technique_list']),
               _d['price'], _d['currency_type']))
        return enc_session({'errcode': 0, 'data': {'dataVer': next_dataver()},
                            'rand_t': time.time()}), '★ 情报上传（记账）'
    if path.endswith('/api/v5/buy_day_intelligence'):
        # `IntelligenceManager:buyIntelligence`（:294-329）读
        #   data.currency_type / data.remove_price / data.intelligence_list
        _d = _intel_load()
        _d['bought'] = True
        _intel_save(_d)
        # ★ 2026-11-25（接口审计 FS-01）：购买成功后的列表也必须包装成
        #   `{id,is_read}`；以前原样回裸 id 数组，客户端 listSort 读 a.is_read
        #   对 nil 排序 → 购买当次界面崩。
        return enc_session({'errcode': 0, 'data': {
            'currency_type': _d.get('currency_type') or 1,
            'remove_price': _d.get('price') or 0,
            'intelligence_list': _intel_entries(_d.get('intelligence_list'),
                                                _d.get('read')),
            'technique_list': _intel_entries(_d.get('technique_list'),
                                             _d.get('read')),
            'dataVer': next_dataver()}, 'rand_t': time.time()}), \
            '★ 情报购买（%d 条，扣 %s）' % (len(_d.get('intelligence_list') or []), _d.get('price'))
    if path.endswith('/api/v5/get_technique_list'):
        _d = _intel_load()
        if not _d.get('technique_list'):        # 老账本/她没传 ⇒ 现补
            _d['technique_list'] = _intel_seed_techniques()
            _intel_save(_d)
        return enc_session({'errcode': 0, 'data': {
            'technique_list': _intel_entries(_d.get('technique_list'), _d.get('read')),
            'dataVer': next_dataver()}, 'rand_t': time.time()}), \
            '★ 江湖秘辛列表（%d 条）' % len(_d.get('technique_list') or [])
    if path.endswith('/api/v5/read_intelligence'):
        _plain = _decode_client_body(body) or ''
        _m = re.search(r'intelligence_id["\']?\s*[:=]\s*["\']?(\d+)', _plain)
        _d = _intel_load()
        _rd = _d.get('read') or []
        if _m and _m.group(1) not in [str(x) for x in _rd]:
            _rd.append(int(_m.group(1)))
            _d['read'] = _rd
            _intel_save(_d)
        return enc_session({'errcode': 0, 'data': {'dataVer': next_dataver()},
                            'rand_t': time.time()}), '★ 阅读情报'
    if path.endswith('/api/v5/get_house_info'):
        # 房契 / 地契：`FangQiModel:reapplyFangQi` / `DiQiModel:reapplyDiQi`
        #   `reapplyFangQi` 读 data.fqId / data.mid / data.loc_mark / data.dpId，
        #   并会 `fqTemplate = self:getFangQiTemplateById(data.fqId)`
        #   ⇒ **fqId 必须是 `familylist.房契模板` 里真实存在的**
        _fq_id = _home_fq()
        _mid = _sticky_home_mid(_fq_id)
        return enc_session({'errcode': 0, 'data': {
            'fqId': _fq_id, 'mid': _mid, 'dpId': '',
            # ★ 2026-11-25（接口审计 FS-04）：`loc_mark` 为空时客户端会
            #   `loc_mark[1]` → `getFbIdByCityDir(nil)` 断言；给一个合法城市方向。
            'loc_mark': [1],
            'location': _homeland_address(_fq_id),
            'name': _home_name(_fq_id), 'houseName': _home_name(_fq_id),
            'person': False, 'dataVer': next_dataver()},
            'rand_t': time.time()}), '★ 房契信息（%s）' % _fq_id
    if path.endswith('/api/v5/get_land_info'):
        # ★ 2026-11-25（接口审计 FS-04）：`DiQiModel:reapplyDiQi` 对 data
        #   直接 `ipairs(data)`，必须是**数组**；以前回房契对象 ⇒ 永远 0 次。
        _now = int(time.time())
        _land = []
        try:
            with open(_scoped_path('homeland_land_state.json'), encoding='utf-8') as _f:
                _d = json.load(_f)
            _owned = _d.get('owned') if isinstance(_d, dict) else None
            if isinstance(_owned, dict):
                _owned = list(_owned.keys())
            if isinstance(_owned, list):
                for _dp in _owned:
                    _dp = str(_dp)
                    if _dp:
                        _land.append({'dpId': _dp, 'now_time': _now,
                                      'create_time': _now})
        except Exception as _e:                     # noqa: BLE001
            log('读地契账失败（按空数组）：%s' % _e)
        return enc_session({'errcode': 0, 'data': _land,
                            'rand_t': time.time()}), \
            '★ 地契补领（%d 张）' % len(_land)
    if path.endswith('/api/v5/get_user_map'):
        # ★★★ 家园地图 —— **整张图由服务端下发**（客户端没有 fb319 之类的地图文件）。
        #   `UserMap:getWebUserMapInfo`（:74-100）→ `initUserMap(data)`：
        #     data.usermap          Helper:tableCover(BaseMap, usermap)，必须含
        #                           mid / name / mapAppearance / mapAppearanceIndex / entryRoom
        #     data.maproom          房间表（fjId / roomType / desc / 连线 / …）
        #     data.roomfurniture    家具表（可空）
        #     data.roomperson       仆人表（可空）
        #     data.owner / data.ver
        #   ★ 以前这里走宽容兜底只回 dataVer ⇒ `initUserMap` 直接 return nil
        #     ⇒ 回调里 `BaseItem.lua:1271 map._isComingIn = true` 报
        #     `attempt to index local 'map'` ⇒ 被 xpcall 吞掉 ⇒ **客户端 UI 整体卡死**
        #     （老板点房契「前往」，出现"你开始施展奇门遁甲…"后就没反应，就是这个）。
        _plain = _decode_client_body(body) or ''
        _m = re.search(r'mid["\']?\s*[:=]\s*["\']?(\d+)', _plain)
        _mid = _m.group(1) if _m else '0'
        if not _mid or _mid in ('0', ''):
            _mid = str(_sticky_home_mid())   # ★ 与房契同一个 mid
        # ★★ 2026-11-08（「搬迁地皮后只在初始地块」）：地图生成必须按**角色作用域**
        #   读取 homeland.json / homeland_land_state.json。迁移后真账在
        #   `data/users/<账号>/roles/<角色>/state/`，包根只是迁移前的旧副本；
        #   以前这里读包根 ⇒ `usermap.dpId` 永远是初始地皮。
        import fz_api as _fzapi_hm
        _hmctx = _fzapi_hm.Ctx(path, headers, body, {
            'enc_session': enc_session, 'decode_body': _decode_client_body,
            'next_dataver': next_dataver, 'log': log, 'here': HERE})
        if homeland is None:
            return enc_session({'errcode': 0, 'data': {'usermap': {}, 'maproom': [],
                                                       'dataVer': next_dataver()},
                                'rand_t': time.time()}), '★ 玩家副本（生成器缺失）'
        _uid = headers.get('userid') or ''
        # 升级过就用新的房型（`upgrande_user_map` 会改 `homeland_state.fqId`）——
        # 这样「升级」不是嘴上说说，**家园地图真的变大**。
        _fq_now = _home_fq()
        # ★★ 2026-12-09（「扩建和改造后的房间重进会消失」）：
        #   同一张房契可能被登记过两个 mid（买房派生 654、客户端旧图 35）。
        #   玩家在旧图里扩建/改造，记录写在旧 mid 下；下次登录客户端用存档的
        #   新 fq.mid 请求，服务端只读新 mid 的旧拷贝 ⇒ 房间没了。
        #   ⇒ 统一定到**房契的规范 mid**，并把该房契下所有 mid 的记录并进来。
        _canon = _canonical_home_mid(_mid, _fq_now)
        if _canon:
            try:
                import fz_api.homeland_furniture as _HFM
                for _other in _home_mids_for_fq(_fq_now):
                    if str(_other) != str(_canon):
                        _HFM.merge_home_state(_hmctx, _canon, _other)
                if str(_canon) != str(_mid):
                    _HFM.merge_home_state(_hmctx, _canon, _mid)
            except Exception as _e_merge:          # noqa: BLE001
                log('家园 mid 记录合并失败（按各自 mid 下发）：%s' % _e_merge)
            if str(_canon) != str(_mid):
                log('家园地图 mid 归一：%s → %s（房契 %s）' % (_mid, _canon, _fq_now))
            _mid = str(_canon)
        # 老板是旧版服务端买的房，存档里 `fq.mid = 0` ⇒ 用存档里的 `fqId` 认房型
        if not homeland.fq_by_mid_exact(_mid, _hmctx):
            homeland.set_mid(_mid, _fq_now, _hmctx)
            log('玩家副本 mid=%s 没有登记 → 按存档房契 %s 生成' % (_mid, _fq_now))
        if _fq_now and homeland.fq_by_mid(_mid, _hmctx) != _fq_now:
            homeland.set_mid(_mid, _fq_now, _hmctx)
        # ★★ 2026-11-15（「游戏进行到第三天，家园又进不去了」）：
        #   以前这里任何异常都会让整条 `get_user_map` 500/空应答；客户端
        #   `UserMap:initUserMap` 拿到空 `usermap` 就 return nil，随后
        #   `BaseItem.lua map._isComingIn` 抛错被 xpcall 吞掉 = **UI 卡死，进不去**。
        #   地图是"永远必须有"的东西：生成失败也回一张最小的合法图（屋外+卧室），
        #   并把 traceback 写进 boot_log.txt，下一次反馈能直接看到根因。
        try:
            _data = homeland.build_user_map(_mid, owner=_uid, ctx=_hmctx)
        except Exception as _e_map:
            import traceback as _tb
            log('★ 家园地图生成异常（回退最小图）：%s' % _e_map)
            try:
                log(_tb.format_exc())
            except Exception:                  # noqa: BLE001
                pass
            _data = {
                'usermap': {'mid': int(_mid) if str(_mid).isdigit() else 0,
                            'name': '家园', 'mapAppearance': '屋外',
                            'mapAppearanceIndex': 'fb999_01',
                            'entryRoom': 'fb999_01', 'BGM': 'bgm001',
                            'roomnum': 1, 'dpId': '', 'fqId': 'yangzhou001',
                            'hxId': 'huxing001', 'houseName': '家园',
                            'location': '家园', 'loc_mark': {}},
                'maproom': [{'fjId': 'fb999_01', 'name': '屋外',
                             'roomType': 'tsfangjian002', 'desc': '这里是你的宅院。',
                             'mid': int(_mid) if str(_mid).isdigit() else 0,
                             'stepMusic': 'jiaobu', 'dirIndex': 0, 'connectPoint': 0,
                             'permission': 0, 'enterable': 1, 'visible': 1,
                             'canLeave': 1, 'mapHide': 0, 'operations': {},
                             'up': 'fb999_02'},
                            {'fjId': 'fb999_02', 'name': '卧室',
                             'roomType': 'tsfangjian011', 'desc': '这里是卧室。',
                             'mid': int(_mid) if str(_mid).isdigit() else 0,
                             'stepMusic': 'jiaobu', 'dirIndex': 0, 'connectPoint': 0,
                             'permission': 0, 'enterable': 1, 'visible': 1,
                             'canLeave': 1, 'mapHide': 0, 'operations': {},
                             'down': 'fb999_01'}],
                'roomfurniture': [], 'roomperson': [],
                'owner': _uid or '', 'ver': 1}
            try:
                import fz_homeland_map as _HMF
                _af, _ai, _ae = _HMF.rebuild_overview(_data['maproom'], 'fb999_01')
                if _af or _ai:
                    _data['usermap']['mapAppearance'] = _af
                    _data['usermap']['mapAppearanceIndex'] = _ai
                    _data['usermap']['entryRoom'] = _ae
                    _data['usermap']['roomnum'] = len(_data['maproom'])
            except Exception as _e_ov:
                log('家园兜底图总览重算失败（用单间图）：%s' % _e_ov)
        _nm = _home_name(_fq_now)
        if _nm:
            _data['usermap']['name'] = _nm
            _data['usermap']['houseName'] = _nm
        _um = _data['usermap']
        # ★★ 2026-10-24（大门/对联）：把 `upload_map_extra` 存的 `map_extra`
        #   （doorId / couplet）塞回 `usermap.extra` —— 客户端 `UserMap:initUserMap`
        #   就是从 `usermap.extra` 读的；以前没人下发 ⇒ 改造完一重登就变回默认
        #   木门、对联消失。
        try:
            import fz_api as _fzapi
            _fxm = __import__('fz_api.homeland_furniture', fromlist=['*'])
            _fxf = getattr(_fxm, 'map_extra_for', None)
            if callable(_fxf):
                _extra = _fxf(_fzapi.Ctx(path, headers, body, {
                    'enc_session': enc_session, 'decode_body': _decode_client_body,
                    'next_dataver': next_dataver, 'log': log, 'here': HERE}), _mid)
                if isinstance(_extra, dict) and _extra:
                    _um.setdefault('extra', {}).update(_extra)
                    log('家园地图附加下发：%s' % sorted(_extra.keys()))
        except Exception as _e5:                    # noqa: BLE001
            log('家园地图附加下发失败（按无 extra）：%s' % _e5)
        # ★★ 家具 & 屋里的人：`get_user_map` 的 `roomfurniture` / `roomperson` 以前一直是空表
        #   ⇒ **家里空荡荡、没管家没仆人**。现在由功能模块提供（它们各自导出 map_* 函数，
        #   这里容错调用 —— 模块还没到位就先空着，不会报错）。
        #   契约：`UserMap:initFurniture` → `FurnitureModel:initFurnitureForUserMap(map, v)`；
        #         `UserMap:initUserMap` → `HomelandRoleUtil:initHomelandMapRole(roleInfo, map)`。
        try:
            import fz_api
            fz_api.load_modules()
            for _mod, _fn, _key in (('homeland_furniture', 'map_furniture', 'roomfurniture'),
                                    ('homeland_person', 'map_persons', 'roomperson')):
                try:
                    _mm = __import__('fz_api.' + _mod, fromlist=['*'])
                    _f = getattr(_mm, _fn, None)
                    if callable(_f):
                        _ctx2 = fz_api.Ctx(path, headers, body, {
                            'enc_session': enc_session, 'decode_body': _decode_client_body,
                            'next_dataver': next_dataver, 'log': log, 'here': HERE})
                        _lst = _f(_ctx2, _mid) or []
                        _data[_key] = _lst
                        log('家园 %s：%d 项' % (_key, len(_lst)))
                except Exception as _e2:            # noqa: BLE001
                    log('家园 %s 取数失败：%s' % (_key, _e2))
            # ★ 房间改造 / 拆房：`maproom` 是上面按房契户型**重新生成**的，不认识
            #   模块里记的改造结果 ⇒ 不改的话"改造"看起来没生效。就地盖一层。
            try:
                _fixmod = __import__('fz_api.homeland_furniture', fromlist=['*'])
                _patch = getattr(_fixmod, 'patch_maproom', None)
                if callable(_patch):
                    _nc = _patch(fz_api.Ctx(path, headers, body, {
                        'enc_session': enc_session, 'decode_body': _decode_client_body,
                        'next_dataver': next_dataver, 'log': log, 'here': HERE}),
                        _mid, _data['maproom'])
                    if _nc:
                        log('家园 maproom 改造补丁：%d 间' % _nc)
            except Exception as _e4:                # noqa: BLE001
                log('家园 maproom 改造补丁失败：%s' % _e4)
        except Exception as _e3:                    # noqa: BLE001
            log('家园 家具/人员模块未就绪：%s' % _e3)
        # ★★ 2026-10-30（「房间改了、家宅地图不变」）：
        #   `build_user_map` 的总览图是按**房契户型**生成的；上面 `patch_maproom`
        #   只改了 `maproom`（改造/拆房/扩建）⇒ 总览图（管家「户型图」/地图节点）
        #   还是旧户型。这里用**补丁后的房间**重算 mapAppearance/Index/入口，
        #   保证三者和 maproom 同源。入口被拆掉时自动回退到「屋外」或首间，
        #   不再出现走进已拆房间被当成出入口的情况。
        try:
            import fz_homeland_map as _HMR
            _mr = _data.get('maproom') or []
            _old_entry = _um.get('entryRoom') or ''
            _app2, _idx2, _entry2 = _HMR.rebuild_overview(_mr, _old_entry)
            if _app2 or _idx2:
                _um['mapAppearance'] = _app2
                _um['mapAppearanceIndex'] = _idx2
                _um['entryRoom'] = _entry2
                _um['roomnum'] = len(_mr)
                if _old_entry != _entry2:
                    log('家园入口修正：%s -> %s（原入口已不存在）' % (_old_entry, _entry2))
                log('家园总览图重算：%d 间房' % len(_mr))
        except Exception as _e6:                    # noqa: BLE001
            log('家园总览图重算失败（按原户型下发）：%s' % _e6)
        log('玩家副本 mid=%s → %s（%d 房间 / 入口 %s / 家具 %d / 人 %d）'
            % (_mid, _nm, len(_data['maproom']), _um.get('entryRoom'),
               len(_data.get('roomfurniture') or []), len(_data.get('roomperson') or [])))
        # ★★ 2026-10-01 老板：跟管家说话只有「交谈」，没有「搬家/房屋事务/招募仆人/房屋改造/
        #   赏赐/户型图/仆人管理」（也没有改名）——因为客户端 `BaseMap:isUserMap()` 判的是
        #       `role:getHomelandAttr("fq").mid == self.mid`
        #   而我们这里把 `usermap.mid` 写成了 **0**，房契上是 **640** ⇒ 判 false ⇒ 那些按钮不出现。
        #   修法：usermap.mid 一律回**客户端请求的那个 mid**（房契下发的 mid 也是同一个），
        #   并把 owner/userid 也补上（好友来访那条路要用）。
        # ★★ 2026-10-23（#15）：「阁下是谁」的最后一环 —— **类型**。
        #   客户端 `Role:getHouseId()` 回的是 `fq.mid`（存档里是**数字**），
        #   而这里以前回的是正则抓出来的**字符串** ⇒ Lua 里 `2 == "2"` 为 false
        #   ⇒ `ServantModule` 判 `isHome=false` ⇒ 已雇佣的管家也只会说「阁下是谁」。
        #   所以 `usermap.mid` 必须回数字（能转就转）。
        try:
            _mid_out = int(float(_mid))
        except (TypeError, ValueError):
            _mid_out = _mid
        _data.setdefault('usermap', {})['mid'] = _mid_out
        if _uid:
            _data['usermap'].setdefault('owner', _uid)
            _data['usermap'].setdefault('userid', _uid)
            _data.setdefault('owner', _uid)
        return enc_session({'errcode': 0, 'data': _data, 'rand_t': time.time()}), \
            '★ 玩家副本/家园地图（mid=%s，%d 房间）' % (_mid, len(_data['maproom']))
    if path.endswith('/api/v5/buy_homeland'):
        # 购房：`BuyHouseLayer.lua:264-279` → `buyHomeland(npcId, fqId)`；
        # 成功后她把响应 `data` 直接喂给 `FangQiModel:getFangQi(data)`：
        #   `getFangQi` 读 `data.mid`（房屋ID）`data.fqId` `data.mapId` `data.location`，
        #   并且要 `data.remove_point`（扣的积分）→ 然后 `role:setHomelandAttr("fq", fq)`。
        # ★ 以前这里 `mid: 0` 且**没回 fqId** ⇒ 存档里 `fq.fqId` 缺、`location` 是 0，
        #   点「前往」时 `mapId = "user_fb_" .. fq.mid` 也没意义。现在记下来。
        _plain = _decode_client_body(body) or ''
        _m = re.search(r'fqId["\']?\s*[:=]\s*["\']?([A-Za-z0-9_]+)', _plain)
        _fq_id = _m.group(1) if _m else 'yangzhou001'
        _mid = _homeland_mid_for(_fq_id)   # ★ 确定性（别用 hash()，每进程都不一样）
        _addr = _homeland_address(_fq_id)
        # ★★ 2026-10-21（对照官方家园攻略）：购房要**真扣银票**
        #   （1500 / 16000 / 32000 / 50000 档）。以前一律 `remove_point: 0` ⇒ 房子白送。
        _price = _homeland_cost(_fq_id)
        if _price > 0:
            try:
                import fz_api.wallet as _W
                if _W.spend(headers, 'yinpiao', _price, ref='buy house %s' % _fq_id) is None:
                    return enc_session({'errcode': 1, 'errmsg': '银票不足，购房需要%d银票。' % _price,
                                        'rand_t': time.time()}), \
                        '★ 购房被拒：银票不足（需 %d）' % _price
            except Exception as _we:            # noqa: BLE001
                log('[家园] 购房扣银票失败（继续）：%s' % _we)
        # ★★ 2026-10-21：换房前先抓**旧 mid** —— `_homesave` 一执行映射就变了。
        _old_mid = 0
        try:
            _old_mid = int(_sticky_home_mid() or 0)
        except Exception:                    # noqa: BLE001
            _old_mid = 0
        _homesave(_mid, _fq_id)
        # ★ 她承诺「仆人、门客、管家家具将会保留」⇒ 换房时把旧家的东西整体搬过去。
        #   不搬的话新 mid 下家园/雇员全是空的（"换房后管家消失"就是这么来的）。
        if _old_mid and int(_mid or 0) and int(_old_mid) != int(_mid):
            try:
                _mctx = fz_api.Ctx(path, headers, body, {
                    'enc_session': enc_session, 'decode_body': _decode_client_body,
                    'next_dataver': next_dataver, 'log': log, 'here': HERE})
                _fmod = __import__('fz_api.homeland_furniture', fromlist=['*'])
                _mig_f = getattr(_fmod, 'migrate_home', None)
                if callable(_mig_f):
                    _mig_f(_mctx, _old_mid, _mid)
                _pmod = __import__('fz_api.homeland_person', fromlist=['*'])
                _mig_p = getattr(_pmod, 'migrate_home', None)
                if callable(_mig_p):
                    _mig_p(_mctx, _old_mid, _mid)
            except Exception as _me:         # noqa: BLE001
                log('[家园] 换房迁移失败：%s' % _me)
        # ★★ 2026-10-21 修「二次购房后搬不过去、管家消失」：
        #   真正的家园状态在 `homeland_state.json`（`HOME_FILE`：fqId / name / employees），
        #   而 `_homesave` 写的是**另一个文件** `homeland.json`（mid→fqId 映射）。
        #   原来只写后者 ⇒ `_home_fq()` 仍回**旧房契** ⇒ `get_house_info` 里房契没变、
        #   客户端自然"搬不过去"；而新 mid 下又没有已雇的人 ⇒ 管家看着像消失了。
        #   ⇒ 购房必须**同时**更新 `homeland_state.json`，且**保留 employees**。
        try:
            _hst = _home_load()
            _old_fq = _hst.get('fqId')
            _hst['fqId'] = _fq_id
            _hst['name'] = None                  # 换房 ⇒ 宅院名回到新房契的默认名
            _home_save(_hst)
            log('购房：fqId=%s→%s mid=%d 地址=%s（保留雇员 %d 人）'
                % (_old_fq, _fq_id, _mid, _addr, len(_hst.get('employees') or [])))
        except Exception as _he:                 # noqa: BLE001
            log('[家园] 购房写 homeland_state 失败：%s' % _he)
        return enc_session({'errcode': 0, 'data': {
            'mid': _mid, 'fqId': _fq_id, 'location': _addr,
            'remove_point': _price,                 # ★ 客户端按这个值扣本地银票
            'mapId': 'fb10', 'houseName': _homeland_name(_fq_id),
            'dataVer': next_dataver()},
            'rand_t': time.time()}), \
            '★ 购房（fqId=%s mid=%d 扣 %d 银票）' % (_fq_id, _mid, _price)
    if path.endswith('/api/v5/get_house_store_list'):
        # 购房列表（`getHouseStoreList`）：房型全部来自她自己的 `familylist.房契模板`
        _list = []
        for i, h in enumerate(homeland.list_houses()):
            if not h['fqId']:
                continue
            _list.append({'id': i + 1, 'fqId': h['fqId'], 'name': h['name'],
                          'typedsc': '这是一间%s，共有%d个房间。' % (h['name'], h['roomnum'] or 0),
                          'cost': h['cost'], 'roomnum': h['roomnum'], 'isBuy': False})
        return enc_session({'errcode': 0, 'data': {'list': _list, 'dataVer': next_dataver()},
                            'rand_t': time.time()}), '★ 购房列表（%d 种真房型）' % len(_list)
    if path.endswith('/api/v5/get_user_group') or path.endswith('/api/v5/get_all_intimacy'):
        # 师门任务「邀请同行」：`getAllPersons` / `getUserGroup` / `getAllIntimacy`
        #   我们没有人脉数据 ⇒ 空表，她会显示"你没有可供选择的同门"（正确行为）
        return enc_session({'errcode': 0, 'data': {'list': [], 'dataVer': next_dataver()},
                            'rand_t': time.time()}), '★ 人脉/同门列表（空）'
    if path.endswith('/api/v5/get_all_persons'):
        return enc_session({'errcode': 0, 'data': {'list': [], 'dataVer': next_dataver()},
                            'rand_t': time.time()}), '★ 全部人物（空）'
    if path.endswith('/api/v5/get_all_rooms'):
        # ★ 2026-11-25（接口审计 FS-05）：客户端把 data 当**裸数组**判空
        #   （`MapIsEmpty(data)`）；以前回 `{list:[],dataVer}` 永远非空，
        #   “有没有书房”恒为真。空房间就回 []。
        return enc_session({'errcode': 0, 'data': [],
                            'rand_t': time.time()}), '★ 全部房间（空数组）'
    # ------------------------------------------------------------------
    # 师门任务 / 师门商店（TeacherTaskLayer 家族）
    # 契约来自逐文件扫 `data.<字段>`：
    #   TeacherTaskLayer           读 data.dev_point / has_reward / get_point / special_time
    #   AppointTeacherTaskLayer    读 data.user_list / refreshCount / record_id
    #   其余都要 dataVer（她 `ServerActionSystem:setDataVersion` 要求数字）
    # ------------------------------------------------------------------
    if path.endswith('/api/v5/get_same_menpai_user_list'):
        # `getTeacherTaskPointList`（指派任务界面）
        return enc_session({'errcode': 0, 'data': {'user_list': [], 'refreshCount': 0,
                                                   'record_id': 0, 'dataVer': next_dataver()},
                            'rand_t': time.time()}), '★ 同门弟子列表（空）'
    if path.endswith('/api/v5/get_zhipai_task_reward'):
        return enc_session({'errcode': 0, 'data': {'list': [], 'has_reward': 0, 'get_point': 0,
                                                   'special_time': 0, 'dataVer': next_dataver()},
                            'rand_t': time.time()}), '★ 师门任务奖励（空）'
    if path.endswith('/api/v5/fresh_task_by_yuanbao'):
        # `refreshTeacherTaskList`（刷新任务列表）
        return enc_session({'errcode': 0, 'data': {'list': [], 'dataVer': next_dataver()},
                            'rand_t': time.time()}), '★ 刷新师门任务（空列表）'
    if path.endswith('/api/v5/get_teacher_shop'):
        return enc_session({'errcode': 0, 'data': {'list': [], 'dataVer': next_dataver()},
                            'rand_t': time.time()}), '★ 师门商店（空货架）'
    # ★ `buy_teacher_good` / `update_menpai_gongxiangdian` / `get_devote_point` /
    #   `add_devote_point` 的**真实现已迁到 `fz_api/content_fill.py`**（模块优先于本文件，
    #   第十一轮第二段：货架与购买必须同一个模块，否则货票两张皮）。下面这几条只剩兜底。
    if path.endswith('/api/v5/buy_teacher_good'):
        return enc_session({'errcode': 0, 'data': {'dataVer': next_dataver()},
                            'rand_t': time.time()}), '★ 购买师门商品（兜底：真实现在 content_fill）'
    if path.endswith('/api/v5/update_menpai_gongxiangdian'):
        return enc_session({'errcode': 0, 'data': {'dataVer': next_dataver()},
                            'rand_t': time.time()}), '★ 更新门派共享点（兜底：真实现在 content_fill）'
    if path.endswith('/api/v5/add_devote_point'):
        return enc_session({'errcode': 0, 'data': {'dev_point': 0, 'dataVer': next_dataver()},
                            'rand_t': time.time()}), '★ 增加师门贡献点（兜底：真实现在 content_fill）'
    if path.endswith('/api/v5/get_teacherBuild_tasks'):
        return enc_session({'errcode': 0, 'data': {'list': [], 'dataVer': next_dataver()},
                            'rand_t': time.time()}), '★ 师门建设任务（空）'
    if path.endswith('/api/v5/get_teacherBuild_items'):
        return enc_session({'errcode': 0, 'data': {'list': [], 'dataVer': next_dataver()},
                            'rand_t': time.time()}), '★ 师门建筑材料（空）'
    if path.endswith('/api/v5/get_teacherBuild_donateInfo'):
        return enc_session({'errcode': 0, 'data': {'buildTeacherExp': 0, 'list': [],
                                                   'dataVer': next_dataver()},
                            'rand_t': time.time()}), '★ 师门建设捐献信息'
    if path.endswith('/api/v5/get_teacherFeat_info'):
        return enc_session({'errcode': 0, 'data': {'list': [], 'count': 0,
                                                   'dataVer': next_dataver()},
                            'rand_t': time.time()}), '★ 师门名绩（空）'
    if path.endswith('/api/v5/get_teacherFeat_reward'):
        return enc_session({'errcode': 0, 'data': {'dataVer': next_dataver()},
                            'rand_t': time.time()}), '★ 领取师门名绩奖励'
    if path.endswith('/api/v5/get_sectGuidance_info'):
        return enc_session({'errcode': 0, 'data': {'list': [], 'dataVer': next_dataver()},
                            'rand_t': time.time()}), '★ 师门指点（空）'
    if path.endswith('/api/v5/get_sectRevitalization_info'):
        return enc_session({'errcode': 0, 'data': {'list': [], 'dataVer': next_dataver()},
                            'rand_t': time.time()}), '★ 振兴门派（空）'
    if path.endswith('/api/v5/get_sectRevitalization_reward'):
        return enc_session({'errcode': 0, 'data': {'dataVer': next_dataver()},
                            'rand_t': time.time()}), '★ 振兴门派奖励'
    if path.endswith('/api/v5/get_sect_supportShop'):
        return enc_session({'errcode': 0, 'data': {'list': [], 'dataVer': next_dataver()},
                            'rand_t': time.time()}), '★ 师门易物堂（空）'
    # ------------------------------------------------------------------
    # 师门建设（TeacherBuildSystem）
    # ------------------------------------------------------------------
    if path.endswith('/api/v5/get_teacherBuild_info'):
        # 契约：`TeacherBuildSystem:__initData(data)`（:96-122）逐个读这些字段；
        #   `getSectLevelData()`（:512）用 `self.__gbpoint >= v.prosperity` 比大小。
        # ★★ 2026-10-25（"一键满级面板没变"）：这里原是**写死常量**的空壳
        #   （gbpoint=5790/其余 0），`teacher_build.snapshot()` 从未被接进来 ⇒
        #   GM 怎么写档面板都不变。现在接真档；失败才回退常量（别让面板崩）。
        try:
            import fz_api as _fza
            _fza.load_modules()
            _tbm = __import__('fz_api.teacher_build', fromlist=['*'])
            _tinfo, _tlst = _tbm.snapshot(_fza.Ctx(path, headers, body, {
                'enc_session': enc_session, 'decode_body': _decode_client_body,
                'next_dataver': next_dataver, 'log': log, 'here': HERE}))
            _tinfo['dataVer'] = next_dataver()
            _tinfo.setdefault('familyStates', {})
            return enc_session({'errcode': 0, 'data': _tinfo,
                                'rand_t': time.time()}), (
                '★ 师门建设信息（teacher_build 真档：gbpoint=%s sgbpoint=%s renown=%s）'
                % (_tinfo.get('gbpoint'), _tinfo.get('sgbpoint'), _tinfo.get('renown')))
        except Exception as _tbe:                   # noqa: BLE001
            log('师门建设信息走真档失败（回退常量）：%s' % _tbe)
        return enc_session({'errcode': 0, 'data': {
            'gbpoint': 5790, 'sgbpoint': 0, 'reputation': 0, 'renown': 0,
            'renownLimit': 100, 'diligent': 10, 'diligentLimit': 100,
            'donate': 0, 'featscount': 0, 'taskNumDay': 0, 'taskNumLimit': 4,
            'guajiInfo': {}, 'familyStates': {},
            'bmaterials1': 0, 'bmaterials2': 0, 'bmaterials3': 0,
            'bmaterials4': 0, 'bmaterials5': 0, 'bmaterials6': 0,
            'dataVer': next_dataver()},
            'rand_t': time.time()}), '★ 师门建设信息（回退常量）'
    if path.endswith('/api/v5/get_teacherBuild_list'):
        # `TeacherBuildSystem:getTeacherBuildData`（:684）→ `setBuildList(data)`，
        #   **data 就是整个应答体**，而 `TeacherBuildListPresenter:setListViewBuildList`
        #   是 `for i,v in ipairs(buildList)`（presenter:52）。
        # ★★ 2026-10-01 关键修复（老板截图：师门建筑面板只有「建筑列表」标题、下面全空）：
        #   以前回的是 `{'list': [...], 'dataVer': N}` ⇒ 客户端 `ipairs` 一个**没有数组部分**的表
        #   ⇒ 遍历 0 次 ⇒ 列表永远是空的（服务端日志还写着"17 种"，所以完全看不出来）。
        #   **这里必须回一个裸数组。**
        # 项结构（她 `TeacherBuildSystem.lua:25-32` 的注释就是权威）：
        #   {buildTypeId="建筑类型id", buildTeacherExp=累计建设值, buildLv=个人开放等级, state=0/1}
        # buildTypeId = `sectBuildInfo.lua` 的 buildingid（100 勤务阁 / 103 论武堂 … 116 易物堂，共 17 种）
        #   ★ `getBuildByExp`（:845）里的 `assert(buildId, ...)` 要求 id 必须能在
        #     `TeacherBuildResManager:getBuildMap()` 里查到 —— 上面这 17 个就是表里的原值。
        # ★★ 2026-10-25：同 info —— 接 teacher_build 真档（原为全 0 常量 ⇒
        #   建筑等级/名位永远 0 级，GM 满级写了也看不见）。保持**裸数组**契约。
        try:
            import fz_api as _fza2
            _fza2.load_modules()
            _tbm2 = __import__('fz_api.teacher_build', fromlist=['*'])
            _ti2, _bl2 = _tbm2.snapshot(_fza2.Ctx(path, headers, body, {
                'enc_session': enc_session, 'decode_body': _decode_client_body,
                'next_dataver': next_dataver, 'log': log, 'here': HERE}))
            if _bl2:
                return enc_session({'errcode': 0, 'data': _bl2,
                                    'rand_t': time.time()}), (
                    '★ 师门建筑列表（teacher_build 真档 %d 种，裸数组：maxLv=%s）'
                    % (len(_bl2), max(int(b.get('buildLv') or 0) for b in _bl2)))
        except Exception as _tbe2:                  # noqa: BLE001
            log('师门建筑列表走真档失败（回退常量）：%s' % _tbe2)
        _builds = [{'buildTypeId': b, 'buildTeacherExp': 0, 'buildLv': 0, 'state': 0}
                   for b in ('100', '101', '102', '103', '104', '105', '106', '107', '108',
                             '109', '110', '111', '112', '113', '114', '115', '116')]
        return enc_session({'errcode': 0, 'data': _builds,
                            'rand_t': time.time()}), '★ 师门建筑列表（回退常量 %d 种，裸数组）' % len(_builds)
    if 'fist' in path:
        # `ServerActionSystem.lua:456-471` createFistInfo ⇒ 必须带数字 dataVer；
        # 而且她 `FistFootSystem:initData` 会直接读这些字段（缺一个就 nil 报错、界面冻住）：
        #   accpoint / reflectExp / feelPoint / characterPoint / guajiInfo / branchInfo
        #   branchInfo[10010..10050] = {exp, costTechnique, techniqueList, characterInUse, characterUnused}
        #   （分支 id 取自 `FistFootSystem.lua` 顶部默认表：10010 拳法 / 10020 掌法 / 10030 爪法 / …）
        branch = {}
        for b in ('10010', '10020', '10030', '10040', '10050'):
            branch[b] = {'exp': 0, 'costTechnique': 0, 'techniqueList': [],
                         'characterInUse': [], 'characterUnused': []}
        return enc_session({'errcode': 0, 'data': {
            'dataVer': next_dataver(), 'accpoint': 0, 'reflectExp': 0, 'feelPoint': 0,
            'characterPoint': 0, 'guajiInfo': {}, 'branchInfo': branch},
            'rand_t': time.time()}), '★ 拳脚信息（结构完整，带 dataVer）'

    # 探索模式：没实现的 /api/v5/* 一律宽容回 errcode=0，
    # 好让她客户端继续往下走、把"真正的下一个坎"暴露出来（之后逐个换成正式实现）。
    # ★ data 里必须带数字 dataVer —— 很多"服务端行为"接口都会读它。
    if _permissive and path.startswith('/api/v5/'):
        # ★★ 「动作类」未实现接口**不能假装成功**：
        #   她的写法基本是 `if status==200 then if errcode==0 then <读一堆 data.xxx> ...`
        #   ⇒ 我们回 errcode=0 就等于**逼她走成功分支**去读我们没给的字段 ⇒
        #   `attempt to index/concatenate a nil value` ⇒ 被 xpcall 吞掉 ⇒ **客户端 UI 整体卡死**
        #   （老板已经撞过好几次：家园前往、情报面板…）
        #   回 `errcode=1 + errmsg` 时她走的是 `PopText(errmsg)` 分支 —— **弹一句话，不崩**。
        #   清单由 `work/tmp_gapaudit.py --emit` 生成（只列**确实会读我们没给字段**的动作接口）。
        _ep = path.split('/api/v5/', 1)[-1].split('/')[0].split('?')[0]
        if _ep in _PERMISSIVE_ACTIONS:
            return enc_session({'errcode': 1, 'errmsg': '该功能尚未开放（服务端未实现）',
                                'data': {'dataVer': next_dataver()},
                                'rand_t': time.time()}), \
                '（动作接口未实现 ⇒ 回 errcode=1 让它走 PopText，避免卡死：%s）' % _ep
        return enc_session({'errcode': 0, 'data': {'dataVer': next_dataver(), 'list': [],
                                                   'state': 0},
                            'rand_t': time.time()}), '（宽容应答，未实现）'
    return None


# ================= 单机版激活（2026-10-02）=================
# 只有包里有 license_required.flag（打包时 --danji）才启用门；模拟器/开发包没有 = 无门。
_LICENSE_PUB_N = 84817395460251824800067504544633785894525151522743219339953354708918154629943478756410972044397269296284326113574808886988322709700376022199808366459538387980734036418107735280386181091639428406548175853352142068874385347293213298290723827400874975174116636160592286145431295596675889651451934205511296001031
_LICENSE_PUB_E = 65537
# [PATCH 2026-10-20] 原为：os.path.exists(<本目录>/license_required.flag)
#   现在**强制关闭**「单机版激活闸」——不再有任何「必须先把设备码提交后台、
#   由后台放行才能游玩」的门。置为常量而非依赖文件，是为了兼容设备上
#   残留的旧 license_required.flag（重解压若不清理旧文件，门也不会复活）。
_DANJI = False
_LICENSE_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'license.json')
_ADMIN_URL = ''   # [PATCH 2026-10-20] 原值 'http://134.175.113.201:8966'（远程管理端：设备状态面板 + 拉黑）。
                  # 本补丁移除全部远程后台依赖，此地址不再被任何代码使用。


def _fz_device_code():
    """设备码：android_id + 机型指纹 的 sha256 前 16 位，4x4 分组。无需任何权限。"""
    aid, fp = '', ''
    try:
        import subprocess
        aid = subprocess.run(['settings', 'get', 'secure', 'android_id'],
                             capture_output=True, timeout=5).stdout.decode().strip()
        fp = subprocess.run(['getprop', 'ro.build.fingerprint'],
                            capture_output=True, timeout=5).stdout.decode().strip()
    except Exception:
        pass
    d = hashlib.sha256((aid + '|' + fp).encode()).hexdigest()[:16].upper()
    return '-'.join(d[i:i + 4] for i in range(0, 16, 4))


def _fz_licensed():
    try:
        with open(_LICENSE_PATH, 'r', encoding='utf-8') as f:
            return json.load(f).get('activated') is True
    except Exception:
        return False


def _fz_verify(device_code, code):
    """公钥验签：加密码 = 生成器私钥对 (WJJH1|设备码规范化) 的 PKCS1v1.5(SHA-256) 签名，base32 分组。"""
    import base64
    try:
        DER = bytes.fromhex('3031300d060960864801650304020105000420')
        norm = ''.join(ch for ch in device_code.upper() if ch.isalnum())
        sig = base64.b32decode(code.replace('-', '').replace('=', ''))
        kb = pow(int.from_bytes(sig, 'big'), _LICENSE_PUB_E, _LICENSE_PUB_N).to_bytes(128, 'big')
        t = DER + hashlib.sha256(('WJJH1|' + norm).encode()).digest()
        expect = b'\x00\x01' + b'\xff' * (128 - len(t) - 3) + b'\x00' + t
        return kb == expect
    except Exception:
        return False


def _fz_banned():
    try:
        with open(_LICENSE_PATH, 'r', encoding='utf-8') as f:
            return json.load(f).get('banned') is True
    except Exception:
        return False


def _fz_allowed():
    try:
        with open(_LICENSE_PATH, 'r', encoding='utf-8') as f:
            return json.load(f).get('allowed') is True
    except Exception:
        return False


def _fz_heartbeat():
    """[PATCH 2026-10-20] 已停用。

    原实现：把 device_code（android_id + 机型指纹的 sha256 前 16 位）与机型
    POST 到远程管理端 http://134.175.113.201:8966/fz_report，再把返回的
    banned / allowed 写回本地 license.json —— 这既是「远程后台检验」的数据面，
    也是一条持续上报设备指纹的出网通道。

    本补丁直接返回，不再产生任何网络行为，也不再改写 license.json。
    """
    return


def _fz_heartbeat_loop():
    while True:
        _fz_heartbeat()
        time.sleep(6 * 3600)


_LAST_HB = [0.0]


def _fz_heartbeat_async():
    """心跳放后台线程：/fz_license 必须秒回（客户端 XHR 只有 10 秒超时，
    曾经同步等心跳导致响应超时被客户端掐断 → 空响应 → 激活页永远黑屏）。"""
    import threading

    def _run():
        try:
            with _HB_LOCK:
                if time.time() - _LAST_HB[0] < 60:
                    return
                _LAST_HB[0] = time.time()
            _fz_heartbeat()
        except Exception:
            pass

    try:
        threading.Thread(target=_run, daemon=True).start()
    except Exception:
        pass


import threading as _threading

_HB_LOCK = _threading.Lock()


if _DANJI:
    try:
        import threading
        threading.Thread(target=_fz_heartbeat_loop, daemon=True).start()
    except Exception:
        pass


def official_host(path):
    if path.startswith('/v1/'):
        return UPDATE_HOST, False
    return API_HOST, True


def sign_headers(path, body):
    """给响应算它要的签名头（见 SIG_EXEMPT 上面的说明）。

    ★ 只给 `/api/v5/*` 加：那才是她 **Lua Http 层**发的请求。
      `/v1/checkUpdate`、`/v1/getMd5List` 是**引擎自己的更新通道**（C++），
      给它加自定义头会把更新流程卡住（本轮实测：加完就停在 getMd5List）。
    """
    if not path.startswith('/api/v5/'):
        return {}
    if any(k in path for k in SIG_EXEMPT):
        return {}
    t = '%.4f' % time.time()
    n = binascii.hexlify(os.urandom(6)).decode('ascii')
    raw = body if isinstance(body, bytes) else str(body).encode('utf-8')
    sig = hashlib.md5(t.encode() + b'&' + n.encode() + b'&' + raw
                      + b'&' + SESSION.get('token', '').encode()).hexdigest()
    return {'time': t, 'nonce': n, 'signature': sig}


def _mark_home_guide_done(headers):
    """把「家园引导」完成标记写进**当前角色档**（get_home_switch 成功时调用）。

    ★ 为什么不能只写 `jy_open_state`：GM 快速通关/正常引导后，当前会话靠客户端
      全局开关放行；但登录读的是角色档 `_inherit_flags["家园引导"]`。只记账时
      如果 `jy_open_state` 的 key 与角色 userid/roleId 对不上，重登仍会看到 1。
      这里直接落角色档，任何读取方都能看到 2。
    """
    try:
        import fz_api.role_data as _RD
        import fz_api.save_transfer as _ST
        p = _RD.canonical_path(headers)
        with _ST._LOCK:
            if not os.path.isfile(p):
                return False
            with open(p, encoding='utf-8') as f:
                doc = json.load(f)
            role = (doc[0] if isinstance(doc, list) and doc else doc)
            if not isinstance(role, dict):
                return False
            flags = role.get('_inherit_flags')
            if not isinstance(flags, dict):
                flags = {}
                role['_inherit_flags'] = flags
            try:
                cur = int(float(flags.get('家园引导') or 0))
            except (TypeError, ValueError):
                cur = 0
            if cur >= 2:
                return True
            flags['家园引导'] = 2
            _RD.write_json_atomic(p, doc)
            log('[家园] 引导完成：角色档 _inherit_flags[家园引导]=2（%s）'
                % os.path.basename(p))
            return True
    except Exception as e:                         # noqa: BLE001
        log('[家园] 写角色档引导完成标记失败：%s' % e)
        return False


class Handler(http.server.BaseHTTPRequestHandler):
    # ★ HTTP/1.1 长连接：HTTP/1.0 每响应即断，游戏 Java 连接池会拿到已被服务端
    #   关闭的死连接 → 请求写进死Socket → 客户端 30 秒超时收不到任何响应
    #   （单机版拆包后主界面卡「请稍后/无法点击」的根因，2026-10-02）。
    protocol_version = 'HTTP/1.1'

    protocol_version = 'HTTP/1.1'
    server_version = 'FzBootServer/2.0'

    def log_message(self, fmt, *args):
        pass

    def _read_body(self):
        n = int(self.headers.get('Content-Length') or 0)
        return self.rfile.read(n) if n > 0 else b''

    def _handle(self, method):
        # ★ `self.path` 含查询串，`path` 只是路径。`/__probe/xxx?a=b` 靠 `self.path`
        #   取参数（客户端真机是 POST JSON 正文，不受影响）。
        full = self.path
        path = urllib.parse.urlsplit(full).path
        try:
            _refresh_scoped_paths()
        except Exception:                          # noqa: BLE001
            pass
        body = self._read_body()
        ts = time.strftime('%H:%M:%S')
        lines = ['=== %s  %s  %s %s' % (ts, self.client_address[0], method, self.path)]
        # 全部请求头都记（她很多接口把 userid/ver 之类放在头里，例如 create_account 的 userid=-1/-3）
        for k, v in self.headers.items():
            if k.lower() in ('host', 'accept-encoding', 'connection'):
                continue
            lines.append('    req.hdr  %s: %s' % (k, v))
        lines.append('    req.body len=%d hex=%s' % (len(body), hex_or_empty(body, 1200)))

        # 给状态页记账（环形缓冲，最多 40 条）
        try:
            _ring_add((ts, self.client_address[0], method, path))
        except Exception:                              # noqa: BLE001
            pass

        # ★★ 发布包的调试面默认关闭：状态页 / 明文探针 / MUD 钱庄桥。
        #    单机游玩不需要它们；需要排障或对接时设 FZ_DEV_TOOLS=1 再启动。
        #    正常客户端走加密协议，不受影响。

        # ★ 状态页：手机/电脑浏览器直接看，不用 Termux、不用签名
        if path in ('/', '/status', '/status/', '/health'):
            if not _DEV_TOOLS:
                self._reply(404, b'not found', 'text/plain;charset=utf-8')
                return
            append_log('    >>> 状态页')
            self._reply(200, status_page().encode('utf-8'), 'text/html;charset=utf-8')
            return

        # ★ 江湖钱庄桥（三世界货币互通 v1，2026-10-05）：MUD(FluffOS) socket→HTTP 调用。
        #   明文 GET + key token；逻辑在 fz_api/bridge_bank.py（热加载，改完不用重启私服）。
        if path == '/bridge/bank':
            if not _DEV_TOOLS:
                self._reply(404, b'not found', 'text/plain;charset=utf-8')
                return
            qs = urllib.parse.parse_qs(urllib.parse.urlsplit(full).query)
            try:
                # bridge_bank 无 ENDPOINTS 不进 load_modules 的 reload 名单，这里显式热加载
                import importlib as _il, sys as _sys, fz_api as _fz
                if 'fz_api.bridge_bank' in _sys.modules:
                    _il.reload(_sys.modules['fz_api.bridge_bank'])
                from fz_api import bridge_bank as _bb
                out = _bb.handle(HERE, lambda m: append_log('    [钱庄桥] ' + str(m)), qs)
            except Exception as _be:       # noqa: BLE001
                out = {'errcode': 500, 'errmsg': 'bridge: %r' % _be}
            append_log('\n'.join(lines) + '\n    >>> 钱庄桥 %s -> %s' % (full, out))
            self._reply(200, json.dumps(out).encode('utf-8'), 'application/json;charset=utf-8')
            return

        # ★ 单机版激活接口（license_required.flag 存在才有效；模拟器/开发包没有 = 无门直通）
        if path in ('/fz_license', '/fz_activate'):
            dc = _fz_device_code()
            if path == '/fz_license':
                # [PATCH 2026-10-20] 不再触发远程心跳；恒定回报「已授权」。
                #   兜底作用：即使客户端仍是旧版（仍会轮询本接口），也能直接进游戏，
                #   不会再停在「等待授权 / 请把设备码发给管理者」的界面。
                act = True
                out = {'activated': act, 'device_code': dc, 'danji': _DANJI is True,
                       'banned': _fz_banned() is True, 'allowed': _fz_allowed() is True}
            else:
                body_obj = {}
                try:
                    body_obj = json.loads(_decode_client_body(body) or '{}')
                except Exception:
                    pass
                okk = _fz_verify(dc, str(body_obj.get('code') or '')) and not _fz_banned()
                if okk:
                    with open(_LICENSE_PATH, 'w', encoding='utf-8') as f:
                        json.dump({'activated': True, 'device_code': dc}, f)
                    _fz_heartbeat_async()
                out = {'activated': okk is True, 'device_code': dc,
                       'errcode': 0 if okk else 1, 'errmsg': '激活成功' if okk else '加密码不匹配'}
            append_log('\n'.join(lines) + '\n    >>> 激活接口 %s -> activated=%s' % (path, out.get('activated')))
            self._reply(200, json.dumps(out).encode('utf-8'), 'application/json;charset=utf-8')
            return

        # ★ 单机版总闸：未激活 或 已被拉黑 时，游戏内容接口一律拒绝。
        #   启动必需的无害接口（时间/配置/资源清单/密钥交换）走白名单放行，
        #   否则客户端卡死在「版本更新中」，激活页根本出不来（2026-10-02 实测踩坑）。
        _BOOT_OK = ('get_time', 'getwebconfig', 'exchange_publickey', 'getmd5list',
                    'checkupdate', 'get_token', 'get_partition_list2')
        if _DANJI and (not (_fz_licensed() or _fz_allowed()) or _fz_banned()) and path.startswith('/api/'):
            if path.rsplit('/', 1)[-1].lower() not in _BOOT_OK:
                append_log('\n'.join(lines) + '\n    >>> 激活闸拦截 %s' % path)
                self._reply(200, json.dumps({'errcode': -999, 'errmsg': '未激活，请先激活'}).encode('utf-8'),
                            'application/json;charset=utf-8')
                return

        # 启动时不能使用静态密钥交换或版本应答：它们可能由另一会话加密。
        ap = os.path.join(ANSWERS_DIR, name_of(path) + '.bin')
        bootstrap_key_paths = ('/api/service/exchange_publickey',
                               '/api/service_android/get_version_info')
        if not path.endswith(bootstrap_key_paths) and os.path.exists(ap):
            with open(ap, 'rb') as f:
                resp = f.read()
            lines.append('    >>> boot_answers 接管 %s len=%d' % (os.path.basename(ap), len(resp)))
            hdrs = sign_headers(path, resp)
            append_log('\n'.join(lines))
            self._reply(200, resp, 'application/json;charset=utf-8', hdrs)
            return

        # 0.5) ★ 自检探针：`/__probe/<接口名>` —— 直接走一遍我们的应答，**明文**返回，
        #      方便一次性把几十个接口全测一遍（不用点模拟器）。
        #      可选 `?a=1&b=2` 作为上行参数（会拼成 JSON 正文）。
        #      ★ 注意：**不要在这里 import urllib**（函数里一旦出现 `import urllib.parse`，
        #        `urllib` 就成了本函数的局部名，上面那句 `urlsplit` 会 UnboundLocalError）。
        if path.startswith('/__probe/'):
            if not _DEV_TOOLS:
                self._reply(404, b'not found', 'text/plain;charset=utf-8')
                return
            u = urllib.parse.urlparse(full)
            ep = u.path.split('/__probe/', 1)[1].strip('/')
            q = urllib.parse.parse_qs(u.query)
            body_obj = {k: (v[0] if len(v) == 1 else v) for k, v in q.items()}
            fake_body = json.dumps(body_obj).encode('utf-8') if body_obj else b''
            out = {'endpoint': ep, 'sent': body_obj}
            try:
                r = dynamic_answer('/api/v5/' + ep, self.headers, fake_body)
            except Exception as e:                   # noqa: BLE001
                out['error'] = repr(e)
                r = None
            if r is None or r[0] is None:
                out['handled'] = False
            else:
                out['handled'] = True
                out['note'] = r[1]
                try:
                    _full = fzc.decrypt(r[0]).decode('utf-8', 'replace')
                    out['len'] = len(_full)
                    try:
                        out['errcode'] = json.loads(_full).get('errcode')
                    except Exception:            # noqa: BLE001
                        out['errcode'] = '?'
                    # ★ 以前截到 4000 字，结果"内容是空列表"这种问题**看不出来**
                    #   （商城四页签里 `items:[]` 排在 3000 多字之后，正好被切掉，
                    #   所以老板截图报"都是空的"时，我的对账脚本还是绿的）。
                    #   现在整段都给（真要用 `/__probe/` 看大应答也无所谓）。
                    out['plain'] = _full
                except Exception as e:               # noqa: BLE001
                    out['plain_error'] = repr(e)
            payload = json.dumps(out, ensure_ascii=False, indent=1).encode('utf-8')
            self._reply(200, payload, 'application/json;charset=utf-8')
            return

        # 0.6) ★★ L2 relay（docs/11 §4.2）：抓包模式下，**登录链路与只读接口跳过本地实现**。
        #      为什么必须跳过：本地回的 `get_token` 是我们自己的 token，官方不认 ⇒
        #      业务接口永远回 609，什么都抓不到。要抓官方真数据，就得让客户端
        #      拿官方的 token 去打官方的接口。
        #      安全闸门不变：只有 `is_l2_forwardable` 里的接口会外发，
        #      任何写操作（buy/use/claim/save/create_account…）仍然本地 404。
        #      ★ `get_game_config` 必须排除：它要走 `relay-rewrite` 把 host 改回本机，
        #        原样转发会让客户端拿到官方 host 然后**绕过我们**。
        if (L2_MODE and is_l2_forwardable(path)
                and not path.endswith('/api/service/get_game_config')):
            raw = capture_forward(method, path, self.headers, body)
            if raw is not None:
                lines.append('    >>> ★ L2 转发官方并原样回传 len=%d' % len(raw))
                append_log('\n'.join(lines))
                self._reply(200, raw, 'application/json;charset=utf-8')
                return
            lines.append('    >>> ★ L2 转发失败，回落到本地实现')

        # 1) 我们自己的应答
        if not _relay_only:
            try:
                got = dynamic_answer(path, self.headers, body)
            except Exception as e:                       # noqa: BLE001
                got = None
                lines.append('    !! 生成应答失败 %r' % e)
                # ★ 2026-10-01：把 traceback 写进 boot_log.txt（stdout 在设备上看不到）
                try:
                    import traceback as _tb2
                    for _ln in _tb2.format_exception(type(e), e, e.__traceback__):
                        for _s in _ln.rstrip('\n').split('\n'):
                            lines.append('    !! ' + _s)
                except Exception:                        # noqa: BLE001
                    pass
            if got is not None and got[0] is not None:
                resp, why = got
                if SESSION['key'] is None or 'exchange_publickey' in path:
                    new_session()
                lines.append('    >>> 我们自己的应答：%s len=%d' % (why, len(resp)))
                hdrs = sign_headers(path, resp)
                if hdrs:
                    lines.append('    >>> 已附签名头 time/nonce/signature')
                append_log('\n'.join(lines))
                self._reply(200, resp, 'application/json;charset=utf-8', hdrs)
                return

        if not _relay:
            # ★ 受权抓包模式：未接管的接口原样转发官方并落盘（见 capture_forward 注释）。
            #   安全闸门：POST 默认**不外发**（官方服务器上那是真实账号，POST 出去等于替它做操作）。
            #   要连 POST 一起抓，显式设 FZ_CAPTURE_POST=1。
            if CAPTURE_ALL:
                _can_fwd = (method == 'GET') or CAPTURE_POST or is_readonly_endpoint(path)
                # ★ L2：额外放行登录链路（`login` / `login_device` / 验证码 …），
                #   否则用户根本登不进去，业务接口永远拿不到。
                if L2_MODE and is_l2_forwardable(path):
                    _can_fwd = True
                if _can_fwd:
                    raw = capture_forward(method, path, self.headers, body)
                    if raw is not None:
                        lines.append('    >>> ★ 抓包转发官方并原样回传 len=%d' % len(raw))
                        append_log('\n'.join(lines))
                        self._reply(200, raw, 'application/json;charset=utf-8')
                        return
                else:
                    lines.append('    >>> ★ 抓包模式但 %s 是写方法，安全闸门拦住（未外发）'
                                 '；要抓请设 FZ_CAPTURE_POST=1' % method)
                    append_log('\n'.join(lines))
            lines.append('    >>> 未接管且 --no-relay => 404')
            append_log('\n'.join(lines))
            self._reply(404, b'')
            return

        # 2) 转发官方 + 落盘（按会话分目录）
        #    ★ 安全闸门（2026-09-29 事故）：写方法默认永不外发。
        #      官方服务器上那个账号是老板的真实账号，POST 出去就等于替他对官方做操作。
        if method != 'GET' and not _relay_writes:
            lines.append('    >>> 未接管；但 %s 是写方法，安全闸门拦住，不外发官方 => 404' % method)
            append_log('\n'.join(lines))
            self._reply(404, b'')
            return
        host, use_tls = official_host(path)
        # ★ HOP_HEADERS + 身份头（`device` 里嵌着 dev_idfv = 客户端 uuid）
        fwd = {k: v for k, v in self.headers.items()
               if k.lower() not in HOP_HEADERS
               and k.lower() not in OUTBOUND_IDENTITY_HEADERS}
        fwd['Accept-Encoding'] = 'identity'
        try:
            conn = (http.client.HTTPSConnection(host, timeout=25, context=ssl.create_default_context())
                    if use_tls else http.client.HTTPConnection(host, timeout=25))
            conn.request(method, self.path, body=body, headers=fwd)
            r = conn.getresponse()
            resp = r.read()
            code = r.status
            lines.append('    <<< 官方 %s code=%d len=%d ct=%s'
                         % (host, code, len(resp), r.getheader('Content-Type')))
            lines.append('    resp.body hex=%s' % hex_or_empty(resp))
            if SESSION['dir'] is None:
                new_session()
            with open(os.path.join(SESSION['dir'], name_of(path) + '.bin'), 'wb') as f:
                f.write(resp)
            conn.close()
        except Exception as e:                           # noqa: BLE001
            lines.append('    <<< 转发失败 %r' % e)
            append_log('\n'.join(lines))
            self._reply(502, b'')
            return

        append_log('\n'.join(lines))
        # 转发回来的官方响应也要按**我们的 token** 重新签名，否则客户端会判 1003
        self._reply(code, resp, extra=sign_headers(path, resp))

    def _reply(self, code, body, ctype='application/octet-stream', extra=None):
        self.send_response(code)
        self.send_header('Content-Type', ctype)
        self.send_header('Content-Length', str(len(body)))
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.send_header('Connection', 'close')
        self.end_headers()
        if body:
            self.wfile.write(body)

    def do_GET(self):
        self._handle('GET')

    def do_POST(self):
        self._handle('POST')


class Server(http.server.ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True


def main():
    global _port, _relay, _relay_writes, _relay_only, _permissive, ROLE_MODE, OUR_SKIN
    ap = argparse.ArgumentParser()
    ap.add_argument('--port', type=int, default=7900)
    ap.add_argument('--relay', action='store_true',
                    help='【危险】允许把未接管的 GET 请求转发官方；默认关。会碰到老板的真实账号，'
                         '只在对照协议时短开，且写方法仍被闸门拦住')
    ap.add_argument('--relay-writes', action='store_true',
                    help='【极其危险】连写方法也转发官方；正常开发永远不要打开')
    ap.add_argument('--no-relay', action='store_true', help='(已废弃，现在是默认行为) 不转发官方')
    ap.add_argument('--relay-only', action='store_true', help='只当记录代理，全部转发官方')
    ap.add_argument('--strict', action='store_true',
                    help='未实现的 /api/v5/* 不宽容应答（转发官方/404），便于看真实缺口')
    ap.add_argument('--role', choices=('official', 'ours'), default='official',
                    help='角色来源：official=客户端上传的那份；ours=work/roles/full.json（功能全开）')
    ap.add_argument('--skin', default='uijiemian1',
                    help='主界面皮肤 uiId：default / uijiemian1..6（她的 UISkinlistConfig）')
    ap.add_argument('--snapshot-only', action='store_true',
                    help='只存一份存档快照然后退出（给计划任务用）')
    ap.add_argument('--no-snapshot', action='store_true', help='启动时不存存档快照')
    a = ap.parse_args()
    _port = a.port
    _relay = (a.relay or a.relay_only) and not a.no_relay
    _relay_writes = a.relay_writes
    _relay_only = a.relay_only
    _permissive = not a.strict
    ROLE_MODE = a.role
    OUR_SKIN = a.skin
    if _relay_writes:
        log('!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!')
        log('!! --relay-writes 已打开：写请求会被转发到官方服务器        !!')
        log('!! 这会把私服数据写进官方账号（2026-09-29 事故就是这么来的）!!')
        log('!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!')
    elif _relay:
        log('!! --relay 已打开：未接管的 GET 会转发官方（写方法已拦）')

    # 必须在监听前确定密钥，落盘失败则退出，不能发放无法续用的密钥。
    ensure_session_key()
    tok = load_session_token()
    if tok:
        SESSION['token'] = tok
        log('续用已保存的 token=%s' % tok)

    for d in (ANSWERS_DIR, CAPTURE_DIR, TEMPLATE_DIR):
        os.makedirs(d, exist_ok=True)
    log('监听 127.0.0.1:%d relay=%s relay_writes=%s relay_only=%s 日志=%s'
        % (_port, _relay, _relay_writes, _relay_only, LOG_PATH))
    if not _relay:
        log('★ 对外零外发：没接管的接口一律本地 404，绝不转发官方（官方账号安全）')

    # ★ 上一次存档导入若被断电/杀进程打断，先按事务日志恢复，再对外服务。
    try:
        import fz_api.save_transfer as _save_transfer
        _rec = _save_transfer.recover_import(HERE)
        if _rec.get('recovered'):
            log('★ 已恢复上一次未完成的存档导入：%s 个文件' % len(_rec.get('restored') or []))
        elif not _rec.get('ok'):
            log('★ 未完成的存档导入恢复失败：%s（备份 %s）'
                % (_rec.get('error'), _rec.get('backup') or _rec.get('journal')))
    except Exception as e:                       # noqa: BLE001
        log('存档导入事务恢复检查失败（不影响服务）：%r' % e)

    # ★ 存档快照：老板 2026-09-29 问"能不能回到昨天" ⇒ 至少要保证**我们自己**有这个能力。
    #   每次启动存一份（同一天只存一份，不覆盖），放在 work/backups/<日期>/。
    #   还原： python fz_snapshot.py --restore <日期>
    if not a.no_snapshot:
        try:
            import fz_snapshot
            fz_snapshot.snapshot()
        except Exception as e:                       # noqa: BLE001
            log('存档快照失败（不影响服务）：%r' % e)
    if a.snapshot_only:
        return
    try:
        # ★ 2026-10-25 安全加固：只监听回环地址。
        #   客户端只连 127.0.0.1（Java 闸门 7901 → Python 7902），不需要对外暴露。
        #   原先绑 0.0.0.0 ⇒ 同局域网任何设备都能直接访问我们的存档/钱包接口。
        Server(('127.0.0.1', _port), Handler).serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == '__main__':
    main()
