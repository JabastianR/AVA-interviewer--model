@echo off
for /f "tokens=5" %%a in ('netstat -ano ^| findstr ":8000" ^| findstr "LISTENING"') do taskkill /PID %%a /F >nul 2>nul
echo Pro Avatar stopped.
timeout /t 2 >nul
