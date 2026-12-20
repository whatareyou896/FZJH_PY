# -*- coding: utf-8 -*-
import os, sys, json, time, socket, tempfile, subprocess, glob
PC_CLIENT = 'E:/PythonProject/fzjh_re/pc_client'
ROOT = 'E:/PythonProject/fzjh_re'
sys.path.insert(0, PC_CLIENT)
PORT = 7900


def _port_open(port, timeout=1.0):
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(timeout)
    try:
        s.connect(('127.0.0.1', port)); return True
    except OSError:
        return False
    finally:
        s.close()


class LocalServer:
    def __init__(self, port=PORT):
        self.port = port; self.proc = None; self.log = None

    def __enter__(self):
        if _port_open(self.port):
            print('[server] reuse', self.port); return self
        jh = os.path.join(ROOT, 'jhserver')
        self.log = tempfile.TemporaryFile(mode='w+', encoding='utf-8', errors='replace')
        cmd = [sys.executable, 'fz_boot_server.py', '--port', str(self.port),
               '--no-relay', '--no-snapshot']
        self.proc = subprocess.Popen(cmd, cwd=jh, stdout=self.log, stderr=subprocess.STDOUT)
        t0 = time.time()
        while time.time() - t0 < 30:
            if _port_open(self.port):
                print('[server] started %.1fs' % (time.time() - t0)); return self
            if self.proc.poll() is not None: break
            time.sleep(0.1)
        self.__exit__(None, None, None)
        raise RuntimeError('server start fail')

    def __exit__(self, *e):
        if self.proc:
            try:
                self.proc.terminate(); self.proc.wait(timeout=5)
            except Exception:
                try:
                    self.proc.kill(); self.proc.wait(timeout=3)
                except Exception:
                    pass
            self.proc = None
        if self.log:
            self.log.close(); self.log = None
        return False


def make_runtime(silent=True):
    from core.boot import BootRuntime
    from core.loop import MainLoop
    b = BootRuntime(silent=silent)
    b.assemble(); b.set_local_role(); b.load_role()
    L = b.L; g = L.globals()
    g.LogSystem = L.execute('return require("app.models.LogSystem.LogSystem")')
    g.LogSystem.enabled = False
    g.PopText = lambda *a: None
    g.PopYuanBaoBuyItemLayer = lambda *a: None
    return b, L, MainLoop(L)


def net_request(L, loop, method, url, body, var='__r', timeout_frames=1200):
    L.execute('''%s={done=false}
Net.request(%r,%s,nil,%r,10,function(status,body,xhr)
 local plain=JMForLua:decrypt(body)
 local okj,doc=pcall(json.decode,plain)
 %s={done=true,status=status,ok=okj,errcode=okj and doc.errcode or -1,errmsg=okj and tostring(doc.errmsg or '') or '',data=okj and doc.data or nil,plain=tostring(plain)}
end)''' % (var, method, url, body, var))
    for _ in range(timeout_frames):
        if L.eval(var + '.done') == True:
            return True
        loop.tick(1.0 / 60); time.sleep(0.003)
    return L.eval(var + '.done') == True


with LocalServer(PORT):
    b, L, loop = make_runtime()
    print('DOMAIN', L.eval('DOMAIN'))
    print('role yuanbao', L.eval('User:getRole():getAttr("yuanbao")'))
    print('role money', L.eval('User:getRole():getAttr("money")'))
    hk = b.handshake(); print('handshake', hk)
    print('wallet files', glob.glob(os.path.join(ROOT, 'jhserver', 'data', 'users', '*', 'wallet.json')))
    print('items files', glob.glob(os.path.join(ROOT, 'jhserver', 'data', 'users', '*', 'items_state.json')))
    ok = net_request(L, loop, 'post', 'DOMAIN.."test_chongzhi/1"', '', '__top')
    print('topup done', ok, L.execute('return __top.errcode, __top.errmsg'))
    ok = net_request(L, loop, 'get', 'DOMAIN.."black_market_store"', '', '__bm')
    print('bm done', ok, L.execute('return __bm.errcode, __bm.errmsg'))
    print('bm currencyList', L.execute('return json.encode(__bm.data and __bm.data.currencyList or nil)'))
    print('bm list[0]', L.execute('local l=__bm.data and __bm.data.list; return l and json.encode(l[1]) or nil'))
    print('bm list count', L.execute('local l=__bm.data and __bm.data.list; return l and #l or 0'))
    ok = net_request(L, loop, 'get', 'DOMAIN.."get_login_reward_list"', '', '__lr')
    print('login list done', ok, L.execute('return __lr.errcode, __lr.errmsg'))
    print('login act_name', L.execute('return __lr.data and __lr.data.act_name'))
    print('page0 state', L.execute('return __lr.data and __lr.data.list and __lr.data.list[1] and __lr.data.list[1].state'))
    print('page0 daily[1]', L.execute('local d=__lr.data and __lr.data.list and __lr.data.list[1] and __lr.data.list[1].daily_reward; return d and json.encode(d[1]) or nil'))
    print('page0 daily count', L.execute('local d=__lr.data and __lr.data.list and __lr.data.list[1] and __lr.data.list[1].daily_reward; return d and #d or 0'))
    ok = net_request(L, loop, 'get', 'DOMAIN.."get_login_yuandan_info"', '', '__yd')
    print('yuandan done', ok, L.execute('return __yd.errcode, __yd.errmsg'))
    print('yuandan relist[1..3]', L.execute('local r=__yd.data and __yd.data.relist; return r and json.encode({r[1],r[2],r[3]}) or nil'))
    # wallet files after topup
    print('wallet files after', glob.glob(os.path.join(ROOT, 'jhserver', 'data', 'users', '*', '**', 'wallet.json'), recursive=True))
    print('items files after', glob.glob(os.path.join(ROOT, 'jhserver', 'data', 'users', '*', '**', 'items_state.json'), recursive=True))
    print('fest files after', glob.glob(os.path.join(ROOT, 'jhserver', 'data', 'users', '*', '**', 'action_festival_state.json'), recursive=True))
