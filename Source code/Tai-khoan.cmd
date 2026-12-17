@echo off
setlocal
cd /d "%~dp0"
set PYTHONUTF8=1
py -3.11 -c "import sys" >nul 2>&1
if errorlevel 1 (
  python setup_local.py --accounts
) else (
  py -3.11 setup_local.py --accounts
)
if errorlevel 1 pause

