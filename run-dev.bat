@echo off
REM Start AuctionScout development servers with OpenSSL fix

echo Starting AuctionScout Backend and Frontend...
echo.

REM Set environment to bypass PostgreSQL's OpenSSL config
set OPENSSL_CONF=

REM Start backend in one window
echo Starting Backend on http://127.0.0.1:8000
start cmd /k "cd backend && python -m uvicorn app.main:app --host 127.0.0.1 --port 8000"

REM Start frontend in another window
echo Starting Frontend on http://localhost:5173
start cmd /k "cd frontend && npm run dev"

echo.
echo Both servers starting in separate windows...
echo Backend:  http://127.0.0.1:8000
echo Frontend: http://localhost:5173
echo.
echo Login with: user1 / langley001  or  user2 / langley002
