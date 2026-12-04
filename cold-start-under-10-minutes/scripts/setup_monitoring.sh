#!/usr/bin/env bash
cd "$(dirname "$0")/.."
mkdir -p logs/cloudwatch-sim
docker compose logs --no-color --timestamps api > logs/cloudwatch-sim/coldstart-api.log
echo "Log group '/coldstart/api' simulated at logs/cloudwatch-sim/coldstart-api.log"
tail -n 5 logs/cloudwatch-sim/coldstart-api.log