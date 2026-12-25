@echo off
title GST Invoice Box Launcher
cd /d "%~dp0"
set "ROOT=%~dp0"

echo.
echo ==========================================
echo       GST INVOICE BOX
echo ==========================================
echo.

echo Checking Backend...

powershell -NoProfile -Command "try { Invoke-WebRequest 'http://127.0.0.1:8000/health' -UseBasicParsing -TimeoutSec 2 | Out-Null; exit 0 } catch { exit 1 }"

if errorlevel 1 (
    echo Backend not running. Starting it...
    start "GST Backend" /D "%ROOT%" "%ROOT%.venv\Scripts\python.exe" -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
) else (
    echo Backend already running. Reusing it.
)

echo.
echo Checking Frontend...

powershell -NoProfile -Command "try { Invoke-WebRequest 'http://127.0.0.1:5174' -UseBasicParsing -TimeoutSec 2 | Out-Null; exit 0 } catch { exit 1 }"

if errorlevel 1 (
    echo Frontend not running. Starting it...
    start "GST Frontend" cmd /k "cd /d ""%ROOT%frontend"" && npm run dev -- --host 127.0.0.1 --port 5174 --strictPort"
) else (
    echo Frontend already running. Reusing it.
)

echo.
echo Waiting for both servers...

powershell -NoProfile -Command "$b=$false;$f=$false;for($i=0;$i -lt 40;$i++){try{Invoke-WebRequest 'http://127.0.0.1:8000/health' -UseBasicParsing -TimeoutSec 2|Out-Null;$b=$true}catch{};try{Invoke-WebRequest 'http://127.0.0.1:5174' -UseBasicParsing -TimeoutSec 2|Out-Null;$f=$true}catch{};if($b -and $f){break};Start-Sleep 1};if($b -and $f){Start-Process 'http://127.0.0.1:5174';exit 0}else{exit 1}"

if errorlevel 1 (
    echo ERROR: One or both servers failed.
    pause
    exit /b 1
)

echo.
echo ==========================================
echo       APPLICATION READY!
echo ==========================================
echo Frontend: http://127.0.0.1:5174
echo Backend:  http://127.0.0.1:8000
echo.

exit /b 0
