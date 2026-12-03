@echo off
setlocal
cd /d "%~dp0"
title Ava + Live Interview - RESET
echo.
echo  This STOPS everything and DELETES all stored data:
echo  uploaded documents, saved interview sessions (Redis), resume vectors (ChromaDB), usage counters.
echo.
set /p ok=Type YES to continue: 
if /i not "%ok%"=="YES" exit /b 0
docker compose down -v
echo  Done.
pause
