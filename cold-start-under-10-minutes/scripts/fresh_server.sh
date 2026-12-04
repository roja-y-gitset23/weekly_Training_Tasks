#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
docker compose down -v --rmi all --remove-orphans || true
docker rmi -f python:3.11-slim postgres:16-alpine redis:7-alpine 2>/dev/null || true
docker builder prune -af
echo "Fresh server ready (no images, no volumes, no build cache)."