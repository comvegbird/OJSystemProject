#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."
mode="${1:-full}"
if [[ "$mode" != full && "$mode" != --deploy-only ]]; then
  echo "Usage: $0 [--deploy-only]" >&2
  exit 2
fi
if [[ "$mode" == --deploy-only && -z "${OJ_TEST_PROJECT:-}" ]]; then
  echo "Set OJ_TEST_PROJECT to the previous integration project." >&2
  exit 2
fi
export COMPOSE_PROJECT_NAME="${OJ_TEST_PROJECT:-ojw2stage6-$(date -u +%Y%m%d%H%M%S)-$$}"
case "$COMPOSE_PROJECT_NAME" in
  ojw2stage6-*) ;;
  *) echo "Use a dedicated project name beginning with ojw2stage6-." >&2; exit 2 ;;
esac
export OJ_DB_NAME=oj_w2_test OJ_DB_USER=oj_w2_test
export OJ_DB_PASSWORD=oj-w2-disposable-db OJ_MYSQL_ROOT_PASSWORD=oj-w2-disposable-root
export OJ_MONGODB_URI='mongodb://mongodb:27017/oj_w2_test?serverSelectionTimeoutMS=3000'
export OJ_RABBITMQ_USER=oj-test OJ_RABBITMQ_PASSWORD=oj-w2-disposable-queue
export OJ_RABBITMQ_ADMIN_USER="$OJ_RABBITMQ_USER" OJ_RABBITMQ_ADMIN_PASSWORD="$OJ_RABBITMQ_PASSWORD"
export JUDGE_SERVICE_TOKEN=oj-w2-disposable-judge-token-stage6-only
export JUDGE_IMAGE=python:3.12.12-slim-bookworm JUDGE_LEASE_SECONDS=300 JUDGE_RECOVERY_POLL_MS=1000
reports="${OJ_TEST_REPORT_DIR:-$PWD/backend/target/stage6/$COMPOSE_PROJECT_NAME}"
mkdir -p "$reports"
compose() { docker compose --profile test -f docker-compose.yml -f deploy/compose.stage6.yml "$@"; }

printf 'Stage 6 isolated project %s (UTC) ' "$COMPOSE_PROJECT_NAME"
date -u +%FT%TZ
docker version --format '{{.Server.Version}} {{.Server.Os}}'
docker compose version
if [[ "$mode" == full ]]; then
compose up -d --wait --wait-timeout 120 mysql redis mongodb rabbitmq
compose exec -T mysql sh -c 'MYSQL_PWD="$MYSQL_ROOT_PASSWORD" mysql -uroot' <<'SQL'
CREATE DATABASE IF NOT EXISTS oj_w2_migration_test CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;
GRANT ALL PRIVILEGES ON oj_w2_migration_test.* TO 'oj_w2_test'@'%';
SQL

export OJ_WORKER_BACKEND_URL=http://tester:8080/api
compose up -d --no-deps --build judge-worker
compose up -d --build tester
test_status=0
compose wait tester || test_status=$?
compose logs --no-color tester
tester=$(compose ps -aq tester)
for artifact in surefire-reports failsafe-reports site/jacoco stage6-smoke.json; do
  if test "$test_status" -eq 0; then
    docker cp "$tester:/build/target/$artifact" "$reports/"
  else
    docker cp "$tester:/build/target/$artifact" "$reports/" 2>/dev/null || true
  fi
done
if test "$test_status" -ne 0; then exit "$test_status"; fi
fi
test -s "$reports/stage6-smoke.json"

unset OJ_WORKER_BACKEND_URL
compose up -d --build --wait --wait-timeout 120 --scale judge-worker=2 backend judge-worker
compose restart backend
compose up -d --wait --wait-timeout 120 backend
compose ps --format 'table {{.Service}}\t{{.Image}}\t{{.Status}}'
payload=$(cat "$reports/stage6-smoke.json")
smoke() {
  docker run --rm -i --network "${COMPOSE_PROJECT_NAME}_default" "$JUDGE_IMAGE" python - "$payload" "$1" < deploy/recheck-w2-persistence.py
}
smoke deployed
trap 'compose start redis >/dev/null 2>&1 || true' EXIT
compose stop -t 1 redis
smoke redis-down
compose start redis
compose up -d --wait --wait-timeout 120 backend
trap - EXIT
echo "Stage 6 verification PASS. Reports: $reports"
