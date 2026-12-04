#!/bin/bash
# OJ 部署看门狗（部署在 ~/oj-app/deploy/watch_oj.sh，crontab 每 5 分钟调用）
# 职责：1) 反向隧道断了就重连（公网 80/登录路径全靠它）
#       2) 后端 8000 没监听就拉起
# 教训（2026-12-02）：先有看门狗，再做任何清理操作。
set -u
OJ=/home/ayanami/oj-app
LOG=$OJ/logs
mkdir -p "$LOG"

# 1) 隧道保活
if ! pgrep -f "ssh -N.*119.29.83.70" >/dev/null; then
  echo "$(date '+%F %T') tunnel down, restarting" >> "$LOG/watchdog.log"
  nohup ssh -N \
    -o ExitOnForwardFailure=yes \
    -o ServerAliveInterval=30 \
    -o ServerAliveCountMax=3 \
    -R 127.0.0.1:8000:127.0.0.1:8000 \
    -R 127.0.0.1:5173:127.0.0.1:5173 \
    -R 127.0.0.1:2222:127.0.0.1:22 \
    ubuntu@119.29.83.70 >> "$LOG/tunnel.log" 2>&1 &
fi

# 2) 后端保活
/home/ayanami/oj-app/deploy/start_oj.sh
