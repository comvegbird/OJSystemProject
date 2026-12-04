#!/bin/bash
# OJ 第 1 周 · 后端启动脚本（部署在 ~/oj-app/deploy/start_oj.sh）
# 幂等：8000 已有监听则直接退出，供 watchdog 每 5 分钟调用
set -u
APP=/home/ayanami/oj-app/backend
LOG=/home/ayanami/oj-app/logs
mkdir -p "$LOG"

if ss -lnt | grep -q ":8000 "; then
  exit 0
fi

cd "$APP"
# 生产判题令牌：部署时已写入 deploy/.judge_token，勿提交仓库
if [ -f /home/ayanami/oj-app/deploy/.judge_token ]; then
  JUDGE_TOKEN=$(cat /home/ayanami/oj-app/deploy/.judge_token)
else
  JUDGE_TOKEN="oj-dev-judge-token"
fi
JUDGE_SERVICE_TOKEN="$JUDGE_TOKEN" nohup .venv/bin/python -m uvicorn app.main:app \
  --host 0.0.0.0 --port 8000 >> "$LOG/backend.log" 2>&1 &
echo "$(date '+%F %T') started backend pid $!" >> "$LOG/watchdog.log"
