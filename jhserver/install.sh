#!/data/data/com.termux/files/usr/bin/sh
# 一键安装：装 python 依赖（离线 deb）+ 解压服务端
set -e
cd "$(dirname "$0")" || exit 1
echo "[1/3] 安装 Python 运行库（离线）"
for f in termux_debs/*.deb; do
    echo "  dpkg -i $f"
    dpkg -i "$f" >/dev/null 2>&1 || dpkg -i "$f"
done
echo "[2/3] 解压服务端"
if [ -f jhserver.zip ]; then
    python -c "import zipfile;zipfile.ZipFile('jhserver.zip').extractall('.')" 2>/dev/null || unzip -o jhserver.zip
fi
echo "[3/3] 权限与自检"
chmod +x start.sh 2>/dev/null || true
python -c "import cryptography; print('  cryptography OK', cryptography.__version__)" || echo "  !! cryptography 没装上"
echo "装好了。运行: sh start.sh"
