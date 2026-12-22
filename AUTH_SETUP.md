# Authentication Setup for AuctionScout

## Overview

AuctionScout now has JWT-based password authentication. Two user accounts are automatically created on first run.

### Default Login Credentials

| Username | Password   |
|----------|-----------|
| user1    | password1 |
| user2    | password2 |

## Running the Application

### Quick Start (Windows)

**Option 1: Batch Script**
```bash
run-dev.bat
```
Opens two new command windows: one for backend, one for frontend.

**Option 2: PowerShell Script**
```powershell
.\run-dev.ps1
```

**Option 3: Manual (if scripts don't work)**

Terminal 1 - Backend:
```bash
set OPENSSL_CONF=
cd backend
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Terminal 2 - Frontend:
```bash
set OPENSSL_CONF=
cd frontend
npm run dev
```

### Access the Application

- **Frontend:** http://localhost:5173
- **Backend API:** http://127.0.0.1:8000
- **API Docs:** http://127.0.0.1:8000/docs

## Technical Details

### How It Works

1. **Login Flow**
   - User enters username/password on login page
   - Frontend sends POST to `/auth/login` with credentials
   - Backend verifies password (bcrypt) and returns JWT token
   - Token stored in browser's localStorage (session-based)

2. **Protected Requests**
   - All API requests include `Authorization: Bearer <token>` header
   - Backend validates token on every request
   - Invalid/expired tokens return 401 Unauthorized

3. **EventSource (Real-time Updates)**
   - EventSource doesn't support custom headers
   - Token passed as URL query parameter: `/api/events/{id}?token=...`

### Database Schema

New `users` table:
```sql
CREATE TABLE users (
  id INTEGER PRIMARY KEY,
  username VARCHAR(50) UNIQUE NOT NULL,
  hashed_password VARCHAR(255) NOT NULL,
  created_at DATETIME WITH TIMEZONE DEFAULT UTC_NOW
)
```

### JWT Configuration

**File:** `backend/app/config.py`

```python
jwt_secret_key: str = "your-secret-key-change-in-production"
jwt_algorithm: str = "HS256"
jwt_expiration_hours: int = 24
```

### Environment Variables (Optional)

```bash
# Override JWT secret in production
JWT_SECRET_KEY=your-secure-random-key

# CORS origins already include:
# - http://localhost:5173
# - http://127.0.0.1:5173
# - https://auction-scout.vercel.app
```

## Troubleshooting

### "Could not determine Node.js install directory"

This is caused by PostgreSQL's OpenSSL config conflicting with Node.js. Fix:
```bash
set OPENSSL_CONF=
npm install
npm run dev
```

The startup scripts (`run-dev.bat`/`run-dev.ps1`) handle this automatically.

### "Invalid username or password"

- Check that you're using `user1`/`password1` or `user2`/`password2`
- Database is in `backend/auction_scout.db` (SQLite)
- Users are created automatically on backend startup

### "401 Unauthorized" on API calls

- Login first to get a token
- Token expires after 24 hours (configurable in config.py)
- Clear browser storage and re-login if needed

## Deployment (Vercel)

Before deploying to production:

1. **Set JWT Secret**
   ```bash
   export JWT_SECRET_KEY="<strong-random-key>"
   ```

2. **Change Default Users** (optional)
   Update `backend/app/main.py` `_create_default_users()` function with your user list

3. **Environment Variables in Vercel**
   - Add `JWT_SECRET_KEY=<your-key>`
   - Existing config already includes Vercel URL in CORS

## API Endpoints

### Authentication

**POST /auth/login**
```json
{
  "username": "user1",
  "password": "password1"
}
```
Returns:
```json
{
  "access_token": "eyJ0eXAi...",
  "token_type": "bearer"
}
```

**GET /auth/me** (Protected)
Returns current user info.

### All Other Endpoints

Require `Authorization: Bearer <token>` header:
- `GET /api/searches` - List searches
- `POST /api/searches` - Create search
- `GET /api/searches/{id}` - Get search details
- `GET /api/lots/{id}/research` - Research lot
- etc.

## Notes

- Both users share the same database (no data isolation)
- Tokens last 24 hours
- Logout clears localStorage (manual, no server-side session)
- Passwords are hashed with bcrypt, never stored in plain text
