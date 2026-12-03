@echo off
setlocal
cd /d "%~dp0"
title Ava + Live Interview - STOP
echo.
echo  Stopping Ava and the interview engine...
docker compose down
echo.
echo  Stopped. Your data (documents, Redis, ChromaDB) is kept.
echo  To start again: double-click START-AVA.bat
timeout /t 4 >nul
