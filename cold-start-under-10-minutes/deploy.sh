#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export DOCKER_BUILDKIT=1 COMPOSE_DOCKER_CLI_BUILD=1
mkdir -p docs logs

ceil_min() { echo $(( ($1 + 59) / 60 )); }
T0=$(date +%s)

echo "==> [1/3] Preparing server: pull latest code + pre-pull base images (parallel)"
if git remote | grep -q .; then git pull --ff-only || true; fi
docker info > /dev/null
for img in python:3.11-slim postgres:16-alpine redis:7-alpine; do
  docker pull -q "$img" > /dev/null &
done
wait
T1=$(date +%s)

echo "==> [2/3] Building images"
docker compose build
T2=$(date +%s)

echo "==> [3/3] Starting stack and waiting for healthy"
docker compose up -d --wait --wait-timeout 180
until curl -fsS http://localhost:8001/health; do sleep 2; done
echo
T3=$(date +%s)

S1=$((T1 - T0)); S2=$((T2 - T1)); S3=$((T3 - T2)); TOT=$((T3 - T0))
RESULT="Server ready: $(ceil_min $S1) min | Images built: $(ceil_min $S2) min | Stack healthy: $(ceil_min $S3) min
Total cold-start: $((TOT / 60)) min $((TOT % 60)) s"

echo
echo "$RESULT"
{
  echo "## Run $(date '+%Y-%m-%d %H:%M:%S')"
  echo "Exact seconds: server=${S1}s build=${S2}s healthy=${S3}s total=${TOT}s"
  echo '```'; echo "$RESULT"; echo '```'; echo
} >> docs/timing.md