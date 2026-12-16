# Auction Scout

Auction Scout collects auction lots and researches comparable prices in a local web app.

## Try it with Docker

Install and start [Docker Desktop](https://www.docker.com/products/docker-desktop/) (using Linux containers), or Docker Engine with Compose on Linux. An internet connection is needed to build the app and research online prices.

1. Extract the entire ZIP into a folder.
2. On Windows, double-click `run-auctionscout.bat`. On macOS or Linux, open a terminal in the extracted folder and run `docker compose up --build -d`.
3. Open [http://localhost:8080](http://localhost:8080). The first build can take several minutes.
4. Enter a public auction catalog URL and click **Search**, or use **Download template** and **Import CSV** to try your own list of lots.

The app and API listen only on your computer, on ports 8080 and 8000. If startup fails, check that Docker is running and those ports are free. From the extracted folder, run `docker compose logs` for details.

To stop the app, run `docker compose down` in that folder. Searches are stored in a local Docker volume and remain available after stopping and restarting. The distribution ZIP does not include the sender's database or environment files, so your copy starts empty.

Search results depend on the auction and price sites being accessible; some sites block automated requests or change their pages. Price research can take time and may return no comparables.

For optional Google Lens research or the official eBay Browse API, create a private `.env` file next to `docker-compose.yml` with `SERPAPI_API_KEY=your-key` and/or `EBAY_ACCESS_TOKEN=your-token`. Run `docker compose up -d` to apply the settings. Neither key is required to start the app.

## Development

The main app uses a Python/FastAPI backend and a React/TypeScript frontend. To run without Docker, use Python 3.11 or newer and Node.js:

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