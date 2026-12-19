import ast, os, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
HERE = r'E:\PythonProject\fzjh_re\jhserver\fz_api'
tot=0; tot_eps=0
rows=[]
for fn in sorted(os.listdir(HERE)):
    if not fn.endswith('.py') or fn.startswith('_'): continue
    src = open(os.path.join(HERE, fn), encoding='utf-8').read()
    try: tree = ast.parse(src)
    except Exception as e: print(fn,'PARSE ERR',e); continue
    eps=None; handle=None; name=None
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for t in node.targets:
                if isinstance(t, ast.Name) and t.id=='ENDPOINTS':
                    try: eps=ast.literal_eval(node.value)
                    except Exception: eps=None
                if isinstance(t, ast.Name) and t.id=='NAME':
                    try: name=ast.literal_eval(node.value)
                    except Exception: name=None
        if isinstance(node, ast.FunctionDef) and node.name=='handle': handle=node
    if eps is None or handle is None:
        print('%-26s NAME=%-20s eps=%s handle=%s (no routing)' % (fn, name, len(eps) if eps is not None else '-', bool(handle)))
        continue
    lits=set()
    for n in ast.walk(handle):
        if isinstance(n, ast.Constant) and isinstance(n.value,str): lits.add(n.value)
    reach=[e for e in eps if e in lits]
    un=[e for e in eps if e not in lits]
    tot+=1; tot_eps+=len(eps)
    rows.append((fn, name, len(eps), len(reach), len(un), un))
print('modules with routes:', tot, 'endpoints:', tot_eps)
for fn,name,n,r,u,un in rows:
    if u:
        print('%-24s NAME=%-18s eps=%-3d in_handle=%-3d NOT_mentioned=%-3d %s' % (fn, name, n, r, u, un[:8]))
