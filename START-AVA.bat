@echo off
setlocal EnableExtensions
cd /d "%~dp0"
title Ava + Live Interview - START
echo.
echo  ===============================================
echo    Starting Ava (body) + Live Mock Interview (brain)
echo  ===============================================
echo.

rem ---- 1. keys present?
if not exist "ava\.env" (
  echo  ava\.env is missing. Copy ava\.env.example to ava\.env and paste your keys, then run this again.
  pause & exit /b 1
)
if not exist "brain\.env" (
  echo  brain\.env is missing. Copy brain\.env.example to brain\.env and paste your keys, then run this again.
  pause & exit /b 1
)

rem ---- 2. Docker installed?
where docker >nul 2>&1
if errorlevel 1 (
  echo  Docker is not installed. Install Docker Desktop first: https://www.docker.com/products/docker-desktop/
  pause & exit /b 1
)

rem ---- 3. Docker engine running? If not, start Docker Desktop and wait.
docker info >nul 2>&1
if not errorlevel 1 goto dockerok
echo  Docker Desktop is not running - starting it now...
if exist "%ProgramFiles%\Docker\Docker\Docker Desktop.exe" start "" "%ProgramFiles%\Docker\Docker\Docker Desktop.exe"
set /a tries=0
:waitdocker
docker info >nul 2>&1
if not errorlevel 1 goto dockerok
set /a tries+=1
if %tries% GEQ 48 goto dockerfail
echo    waiting for Docker... (%tries%/48)
timeout /t 5 /nobreak >nul
goto waitdocker
:dockerfail
echo.
echo  Docker did not start. Open Docker Desktop yourself, wait for the green "Engine running", then run this file again.
pause & exit /b 1

:dockerok
echo  Docker is ready.

rem ---- 3b. Are the ports we need free? (a leftover container or another program can hold them)
set "PORT=8080"
set "CP=18001"
set "RP=16379"
if exist ".env" for /f "usebackq tokens=1,* delims==" %%a in (".env") do (
  if /i "%%a"=="PUBLIC_PORT" for /f "tokens=1" %%v in ("%%b") do set "PORT=%%v"
  if /i "%%a"=="CHROMA_HOST_PORT" for /f "tokens=1" %%v in ("%%b") do set "CP=%%v"
  if /i "%%a"=="REDIS_HOST_PORT" for /f "tokens=1" %%v in ("%%b") do set "RP=%%v"
)
set "busy="
for %%p in (%PORT% %CP% %RP%) do (
  netstat -ano | findstr /R /C:":%%p .*LISTENING" >nul 2>&1 && (echo  Port %%p is already in use. & set "busy=1")
)
if defined busy (
  echo.
  echo  Something else on this PC is using a port above. It is usually an OLD container. Check with:  docker ps
  echo  Stop it with:  docker stop ^<container name^>     - or - change the ports in a file called .env  ^(see .env.example^)
  echo.
  docker ps --format "   running container: {{.Names}}  {{.Ports}}"
  echo.
  pause & exit /b 1
)
echo.
echo  Building and starting the 5 containers.
echo  FIRST TIME takes 10-25 minutes (downloads about 4 GB). Next starts take under a minute.
echo.
docker compose up -d --build --wait --wait-timeout 900
if errorlevel 1 goto failed

echo.
echo  =====================================================
echo    READY  -  opening http://localhost:%PORT%
echo    To stop everything: double-click STOP-AVA.bat
echo  =====================================================
start "" "http://localhost:%PORT%"
timeout /t 5 >nul
exit /b 0

:failed
echo.
echo  Something did not start. The last lines of the logs are below. Send them to me if you need help.
echo  -----------------------------------------------------------------
docker compose ps
docker compose logs --tail=40 brain ava
echo  -----------------------------------------------------------------
pause
exit /b 1
