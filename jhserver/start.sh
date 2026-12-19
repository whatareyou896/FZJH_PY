#!/data/data/com.termux/files/usr/bin/sh
# 启动私服（关掉终端就停；想后台常驻见 安装说明.md）
cd "$(dirname "$0")" || exit 1
echo "私服启动中 ... 端口 7900"
exec python fz_boot_server.py --port 7900 --no-relay
