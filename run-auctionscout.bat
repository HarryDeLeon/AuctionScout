@echo off
setlocal

pushd "%~dp0"
if errorlevel 1 (
  echo Could not open the AuctionScout folder.
  pause
  exit /b 1
)

where docker >nul 2>&1
if errorlevel 1 (
  echo Docker is not installed or not on PATH.
  echo Install Docker Desktop and try again.
  popd
  pause
  exit /b 1
)

docker info >nul 2>&1
if errorlevel 1 (
  echo Docker is not running. Start Docker Desktop and try again.
  popd
  pause
  exit /b 1
)

docker compose version >nul 2>&1
if errorlevel 1 (
  echo Docker Compose is not available. Update Docker Desktop and try again.
  popd
  pause
  exit /b 1
)

echo Starting AuctionScout with Docker Compose...
docker compose up --build -d
if errorlevel 1 (
  echo.
  echo Failed to start containers.
  echo Check that ports 8080 and 8000 are available, then try again.
  popd
  pause
  exit /b 1
)

echo Waiting for AuctionScout to become ready...
powershell -NoProfile -Command "$deadline = (Get-Date).AddSeconds(90); $lastError = 'Unexpected health response'; while ((Get-Date) -lt $deadline) { try { $health = Invoke-RestMethod -Uri 'http://127.0.0.1:8080/api/api/health' -TimeoutSec 3; if ($health.status -eq 'ok') { exit 0 } } catch { $lastError = $_.Exception.Message }; Start-Sleep -Seconds 2 }; Write-Error ('Health check failed: ' + $lastError); exit 1"
if errorlevel 1 (
  echo.
  echo AuctionScout did not become ready. Run docker compose logs to see details.
  popd
  pause
  exit /b 1
)

echo.
echo AuctionScout is ready.
echo Frontend: http://localhost:8080
echo API health (direct): http://localhost:8000/api/health
echo API health (through frontend proxy): http://localhost:8080/api/api/health
echo.
echo To stop later, run: docker compose down
start "" "http://localhost:8080"
popd
pause
