@echo off
setlocal

pushd "%~dp0backend"
if errorlevel 1 exit /b 1

python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
set "exit_code=%errorlevel%"

popd
exit /b %exit_code%
