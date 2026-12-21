# Auction Scout

Auction Scout collects auction lots and researches comparable prices in a local web app.

## Try it with Docker

Install and start [Docker Desktop](https://www.docker.com/products/docker-desktop/) (using Linux containers), or Docker Engine with Compose on Linux. An internet connection is needed to build the app and research online prices.

1. Extract the entire ZIP into a folder.
2. On Windows, double-click `run-auctionscout.bat`. On macOS or Linux, open a terminal in the extracted folder and run `docker compose up --build -d`.
3. Open [http://localhost:8080](http://localhost:8080). The first build can take several minutes.
4. Enter a public auction catalog URL and click **Search**.

The app and API listen only on your computer, on ports 8080 and 8000. If startup fails, check that Docker is running and those ports are free. From the extracted folder, run `docker compose logs` for details.

To stop the app, run `docker compose down` in that folder. Searches are stored in a local Docker volume and remain available after stopping and restarting. The distribution ZIP does not include the sender's database or environment files, so your copy starts empty.

Search results depend on the auction and price sites being accessible; some sites block automated requests or change their pages. Price research can take time and may return no comparables.

For optional Google Lens research or the official eBay Browse API, create a private `.env` file next to `docker-compose.yml` with `SERPAPI_API_KEY=your-key` and/or `EBAY_ACCESS_TOKEN=your-token`. Run `docker compose up -d` to apply the settings. Neither key is required to start the app.

## Password protection on Vercel

For a Vercel Hobby deployment with the dashboard and API on the same hostname:

1. Keep the Vercel **Root Directory** at the repository root. Keep your existing build, output, and API routing settings. The **Install Command** must install the dependencies in `frontend` (for example, `npm ci --prefix frontend`).
2. In **Project Settings → Environment Variables**, add `AUCTIONSCOUT_PASSWORD` for Production and any Preview environments you use. Generate a unique password with at least 20 letters, digits, or printable ASCII symbols, without spaces. Keep it server-side; do not give it a `VITE_` prefix or commit it.
3. Redeploy. Open the HTTPS site in a private browser window and sign in with username `auctionscout` and the password you set. The browser remembers the credentials for the session; use a private window and close it to sign out.
4. From a fresh session, verify that both `/` and `/api/searches` request credentials and that live search progress works after signing in. The new deployment blocks access if the password is missing or invalid.

This protects routes on the updated Vercel deployment, not older deployment URLs or a separately reachable API. Delete or restrict any older public deployments, and make sure there is no public backend URL that bypasses the password check. Local development and Docker are unchanged.

## eBay account deletion notifications on Vercel

1. Keep the Vercel Root Directory at the repository root so Vercel can discover the webhook in `api`. Under **Storage**, create a **private** Vercel Blob store and connect it to this project's Production environment. Vercel supplies the store configuration to the function. Do not use a public store.
2. Add these server-side **Production** environment variables in Vercel:
   - `EBAY_DELETION_VERIFICATION_TOKEN`: generate with `python -c "import secrets; print(secrets.token_urlsafe(32))"`. Keep it private.
   - `EBAY_APP_ID` and `EBAY_CERT_ID`: use the Production keyset, not Sandbox. The initial URL challenge needs only the verification token. The webhook uses these credentials to obtain eBay's signing public key for POST notifications after the keyset is enabled; this does not change how Browse search is configured.
3. Redeploy. In [eBay Alerts and Notifications](https://developer.ebay.com/my/push?env=production), enter `https://auction-scout.vercel.app/api/ebay/account-deletion` (no trailing slash) and the same verification token. Save the settings and send eBay's test notification. This webhook's GET and POST are the only requests exempted from the app password.
4. Check the private Blob store's `ebay-account-deletion/` folder in Vercel Storage. Use the [authenticated Vercel Blob CLI](https://vercel.com/docs/cli/blob) with `vercel blob get <pathname> --access private` if you need to download a notice. Verified notifications are saved for manual review, one file per notification ID. Monitor the queue, review and remove any applicable account data promptly, then remove the notice file when it is no longer needed. The webhook does not delete saved research automatically. Do not put these files in a public location or share the contents.

## Development

The main app uses a Python/FastAPI backend and a React/TypeScript frontend. To run without Docker, use Python 3.11 or newer and Node.js.

### Windows launchers

From the repository root, install dependencies the first time or after they change:

```powershell
Push-Location .\backend
python -m pip install -e ".[dev]"
Pop-Location
npm.cmd ci --prefix .\frontend
```

Run `.\run-backend.bat` in one terminal and `.\run-frontend.bat` in another. Open [http://127.0.0.1:5173](http://127.0.0.1:5173) for the dashboard or [http://127.0.0.1:8000/api/health](http://127.0.0.1:8000/api/health) to check the API. Press **Ctrl+C** in each terminal to stop. The Vercel password prompt does not apply to these local servers.

If npm fails because `OPENSSL_CONF` points to an invalid file, correct the path. If you do not need a custom OpenSSL configuration, run `Remove-Item Env:OPENSSL_CONF` in that PowerShell terminal and retry.

### Manual startup

```bash
cd backend
python -m pip install -e ".[dev]"
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

In a second terminal:

```bash
cd frontend
npm ci
npm run dev
```

The frontend development server defaults to [http://localhost:5173](http://localhost:5173). To run the backend tests from the full source checkout (tests are not included in the distribution ZIP):

```bash
cd backend
python -m pytest -m "not live"
```

```bash
cd frontend
npm run build
```

To create a fresh Windows distribution, run `package-auctionscout.bat`. It writes a ZIP to `dist` containing only the application files needed for the Docker setup.

## License

MIT License