@echo off
cd /d "%~dp0"
set PY=python
where python >nul 2>nul || set PY=py
echo Starting Pro Avatar at http://localhost:8000 ...
start "ProAvatarServer" /min %PY% server.py
timeout /t 2 >nul
start "" http://localhost:8000
