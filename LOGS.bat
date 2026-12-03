@echo off
cd /d "%~dp0"
title Ava + Live Interview - LOGS (Ctrl+C to close)
docker compose ps
echo.
docker compose logs -f --tail=80
