#!/usr/bin/env bash
# 启动 飞书 → DSH Agent 桥接守护进程（前台运行，Ctrl+C 退出）
# 生产环境建议用 systemd：见 feishu-bridge.service
set -euo pipefail
cd "$(dirname "$0")"

PY="$(command -v python3 || echo /home/zxx/wq_env/bin/python)"
exec "$PY" bridge.py "$@"
