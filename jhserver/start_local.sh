#!/usr/bin/env bash
# 路线 2 · 本机一键启动私服（Git Bash / Linux / macOS 用）
# 自动选对 Python（需 cryptography）、启动前存快照、固定 7900 + 不外发。
set -e
cd "$(dirname "$0")"

PORT="${1:-7900}"
PY_DEF="D:/software/python/python"

echo "== 路线2 · 本机私服 =="

# 1) 选一个带 cryptography 的 Python
PY=""
for cand in "$PY_DEF" python3 python; do
    if command -v "$cand" >/dev/null 2>&1 && "$cand" -c "import cryptography" >/dev/null 2>&1; then
        PY="$cand"
        break
    fi
done
if [ -z "$PY" ]; then
    echo "!! 找不到带 cryptography 的 Python。"
    echo "   本机已知可用: D:/software/python/python"
    echo "   或安装依赖:  python -m pip install pycryptodome"
    exit 1
fi
echo "Python: $PY"

# 2) 启动前存一份存档快照（失败不阻断启动）
echo "-- 存档快照 --"
"$PY" fz_snapshot.py --tag "启动前" || echo "   (快照跳过，不影响启动)"

# 3) 启动私服（前台运行；Ctrl+C 停止）
echo "-- 启动私服 127.0.0.1:$PORT --"
echo "   客户端域名需指向 127.0.0.1:$PORT（APK 内置补丁已改写）"
echo "   Ctrl+C 停止；日志见 boot_log.txt"
exec "$PY" fz_boot_server.py --port "$PORT" --no-relay
