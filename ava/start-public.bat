@echo off
cd /d "%~dp0"
set /p ACCESS_PASSWORD=Choose a password for your public link: 
if "%ACCESS_PASSWORD%"=="" (echo A password is required. & pause & exit /b)
set PY=python
where python >nul 2>nul || set PY=py
start "ProAvatarServer" /min %PY% server.py
timeout /t 2 >nul
where cloudflared >nul 2>nul
if errorlevel 1 (
  echo.
  echo Server is running at http://localhost:8000 with your password.
  echo To get a public https link, install cloudflared or ngrok, then run:
  echo    cloudflared tunnel --url http://localhost:8000
  pause
) else (
  cloudflared tunnel --url http://localhost:8000
)
