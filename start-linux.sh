#!/bin/sh
# Run this file to open the joseki library in your browser (Linux): sh start-linux.sh
cd "$(dirname "$0")" || exit 1
if command -v python3 >/dev/null 2>&1; then
  exec python3 pipeline/serve.py
fi
echo "没有找到 Python 3，直接用浏览器打开 index.html。/ Python 3 was not found, opening index.html directly."
xdg-open index.html
