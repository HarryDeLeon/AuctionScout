@echo off
setlocal

pushd "%~dp0frontend"
if errorlevel 1 exit /b 1

if not exist "node_modules\.bin\vite.cmd" (
  echo Frontend dependencies are missing. Run npm ci in the frontend folder first. >&2
  popd
  exit /b 1
)

set "VITE_API_BASE_URL=http://127.0.0.1:8000"
call npm.cmd run dev -- --host 127.0.0.1 --port 5173 --strictPort
set "exit_code=%errorlevel%"

popd
exit /b %exit_code%
