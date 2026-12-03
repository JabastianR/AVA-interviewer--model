#!/usr/bin/env bash
# macOS / Linux quick start
cd "$(dirname "$0")"
[ -f config/api-keys.env ] || { echo "Copy config/api-keys.env.example to config/api-keys.env and paste your keys first."; exit 1; }
docker info >/dev/null 2>&1 || { echo "Start Docker Desktop first."; exit 1; }
docker compose up -d --build --wait --wait-timeout 900 || { docker compose ps; docker compose logs --tail=40 brain ava; exit 1; }
PORT=$(grep -s '^PUBLIC_PORT=' .env | cut -d= -f2); PORT=${PORT:-8080}
echo "READY: http://localhost:$PORT"
(command -v open >/dev/null && open "http://localhost:$PORT") || (command -v xdg-open >/dev/null && xdg-open "http://localhost:$PORT") || true
