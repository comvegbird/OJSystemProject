#!/usr/bin/env bash
# F · 第 1 周冒烟测试一键运行（Git Bash / Linux）
# 流程：重置种子数据 → 起独立端口服务 → 跑冒烟 → 无论成败都收掉服务
# 用法：bash test/run_smoke_week1.sh
# 可选环境变量：SMOKE_PORT(默认 8100)、PYTHON(默认 .venv-f/Scripts/python.exe 或 python)、JUDGE_TOKEN

set -u
cd "$(dirname "$0")/.."   # 仓库根目录
ROOT="$(pwd)"
PORT="${SMOKE_PORT:-8100}"

# 选 Python：优先 backend/.venv-f，其次系统 python
if [ -z "${PYTHON:-}" ]; then
  if [ -x "backend/.venv-f/Scripts/python.exe" ]; then
    PY="backend/.venv-f/Scripts/python.exe"
  elif [ -x "backend/.venv-f/bin/python" ]; then
    PY="backend/.venv-f/bin/python"
  else
    PY="python"
  fi
else
  PY="$PYTHON"
fi
echo "== 使用解释器：$PY（端口 $PORT）=="
# 子 shell 里会 cd backend，解释器路径需为绝对路径
case "$PY" in
  /*) ;;
  *) PY="$ROOT/${PY#./}" ;;
esac

# 1. 重置种子数据（服务未启动时执行，避免 SQLite 锁）
(cd backend && "$PY" -m app.seed --reset) || { echo "种子数据重置失败"; exit 1; }

# 2. 起服务（独立端口，不占用开发常用 8000）
(cd backend && exec "$PY" -m uvicorn app.main:app --port "$PORT") &
SERVER_PID=$!
trap 'kill "$SERVER_PID" 2>/dev/null' EXIT

# 3. 等服务就绪（最多 15 秒）
READY=0
for _ in $(seq 1 30); do
  if curl -sf -o /dev/null "http://127.0.0.1:$PORT/docs"; then READY=1; break; fi
  sleep 0.5
done
if [ "$READY" != "1" ]; then echo "服务未在 15 秒内就绪"; exit 1; fi

# 4. 跑冒烟
export BASE_URL="http://127.0.0.1:$PORT"
"$PY" "$ROOT/test/smoke_week1_f.py"
EXIT_CODE=$?

exit $EXIT_CODE
