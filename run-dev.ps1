# Start AuctionScout development servers with OpenSSL fix
$env:OPENSSL_CONF = ""

Write-Host "Starting AuctionScout Backend and Frontend..." -ForegroundColor Cyan
Write-Host ""

# Start backend
Write-Host "Starting Backend on http://127.0.0.1:8000" -ForegroundColor Green
Start-Process -NoNewWindow -WorkingDirectory "backend" -FilePath "python" -ArgumentList "-m uvicorn app.main:app --host 127.0.0.1 --port 8000"

# Start frontend
Write-Host "Starting Frontend on http://localhost:5173" -ForegroundColor Green
Start-Process -NoNewWindow -WorkingDirectory "frontend" -FilePath "npm" -ArgumentList "run dev"

Write-Host ""
Write-Host "Both servers are starting..." -ForegroundColor Cyan
Write-Host "Backend:  http://127.0.0.1:8000" -ForegroundColor Yellow
Write-Host "Frontend: http://localhost:5173" -ForegroundColor Yellow
Write-Host ""
Write-Host "Login credentials:" -ForegroundColor Cyan
Write-Host "  user1 / langley001" -ForegroundColor Yellow
Write-Host "  user2 / langley002" -ForegroundColor Yellow
