@echo off
setlocal
chcp 65001 >nul
title Codex Swarm
set "PYTHONUTF8=1"
set "SWARM_PY=python"
python -I -B -c "import sys; sys.exit(sys.version_info[:2] < (3, 9))" >nul 2>nul
if errorlevel 1 (
    py -3 -I -B -c "import sys; sys.exit(sys.version_info[:2] < (3, 9))" >nul 2>nul
    if errorlevel 1 goto :python_missing
    set "SWARM_PY=py -3"
)
if "%~1"=="" goto :select
%SWARM_PY% -X utf8 -B "%~dp0scripts\console.py" --workspace "%~f1"
goto :result
:select
%SWARM_PY% -X utf8 -B "%~dp0scripts\console.py" --workspace "%USERPROFILE%" --pick
:result
if errorlevel 1 (
    echo.
    echo Khong mo duoc Swarm. Thu keo thu muc du an vao Swarm.cmd.
    pause
    exit /b 1
)
exit /b 0
:python_missing
echo Swarm can Python 3.9+ trong PATH. Kiem tra python --version hoac py -3 --version.
pause
exit /b 1
