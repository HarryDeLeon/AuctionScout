import { FormEvent, useEffect, useMemo, useRef, useState } from "react";
import { Login } from "./Login";

type SearchSummary = {
  id: number;
  name: string | null;
  url: string;
  site: string;
  status: string;
  progress_done: number;
  progress_total: number;
  price_sort_order: "asc" | "desc";
  include_sold_items: boolean;
  warning?: string | null;
  error?: string | null;
};

type Research = {
  low: number | null;
  high: number | null;
  median: number | null;
  confidence: number;
  sample_size: number;
  query_text: string;
  warning?: string | null;
  valuation?: Valuation | null;
  comparables: Comparable[];
};

type Comparable = {
  id: number;
  source: string;
  title: string;
  price: number;
  currency: string;
  condition?: string | null;
  url: string;
  listing_type?: string;
  similarity?: number;
  price_type?: string;
  normalized_price_cad?: number | null;
  match_score?: number | null;
  match_decision?: string;
  match_reasons?: string[];
  conflict_reasons?: string[];
  user_decision?: "pending" | "accepted" | "rejected";
  user_decision_note?: string | null;
  user_decision_at?: string | null;
};

type ValuationBand = {
  low: number;
  high: number;
  median: number;
  sample_size: number;
};

type Valuation = {
  new_retail?: ValuationBand | null;
  used_market?: ValuationBand | null;
  completed_sales?: ValuationBand | null;
  expected_resale_value?: number | null;
  max_total_acquisition_cost?: number | null;
  max_recommended_hammer_bid?: number | null;
  confidence_label: string;
  evidence_count: number;
  insufficient_evidence: boolean;
  assumptions: Record<string, number>;
  current_bid_all_in_cost?: number | null;
  current_bid_margin_indicator: string;
};

type Lot = {
  id: number;
  lot_number: string | null;
  title: string;
  current_bid: number | null;
  opening_bid: number | null;
  lot_url: string | null;
  latest_research: Research | null;
};

type SearchDetail = SearchSummary & {
  min_price: number | null;
  max_price: number | null;
  max_items: number;
  keywords: string | null;
  lots: Lot[];
};

type SortField = "lot" | "title" | "bid" | "quick_bid" | "low" | "high" | "median" | "confidence" | "margin";
type SortDirection = "asc" | "desc";

const envApiBase = (import.meta.env.VITE_API_BASE_URL as string | undefined)?.trim();
const API_BASE = (envApiBase && envApiBase.length > 0 ? envApiBase : "http://127.0.0.1:8000").replace(/\/+$/, "");

function getAuthHeaders(token: string | null) {
  const headers: Record<string, string> = {};
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }
  return headers;
}

export function App() {
  const [token, setToken] = useState<string | null>(() => {
    return typeof window !== "undefined" ? localStorage.getItem("auth_token") : null;
  });
  const [searchName, setSearchName] = useState("");
  const [url, setUrl] = useState("https://www.liveauctioneers.com/");
  const [minPrice, setMinPrice] = useState("");
  const [maxPrice, setMaxPrice] = useState("");
  const [maxItems, setMaxItems] = useState(20);
  const [priceSortOrder, setPriceSortOrder] = useState<"asc" | "desc">("asc");
  const [keywords, setKeywords] = useState("");
  const [includeSoldItems, setIncludeSoldItems] = useState(false);
  const [csvFile, setCsvFile] = useState<File | null>(null);
  const [searchId, setSearchId] = useState<number | null>(null);
  const [search, setSearch] = useState<SearchDetail | null>(null);
  const [history, setHistory] = useState<SearchSummary[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [isImporting, setIsImporting] = useState(false);
  const [rerunLotId, setRerunLotId] = useState<number | null>(null);
  const [selectedLotId, setSelectedLotId] = useState<number | null>(null);
  const [decisionBusyId, setDecisionBusyId] = useState<number | null>(null);
  const [sortField, setSortField] = useState<SortField>("margin");
  const [sortDirection, setSortDirection] = useState<SortDirection>("desc");
  const activeSearchId = useRef<number | null>(null);
  const latestSearchRequest = useRef(0);
  const latestHistoryRequest = useRef(0);

  function handleLogin(newToken: string) {
    setToken(newToken);
    localStorage.setItem("auth_token", newToken);
  }

  function handleLogout() {
    setToken(null);
    localStorage.removeItem("auth_token");
  }

  function selectSearch(id: number | null) {
    activeSearchId.current = id;
    latestSearchRequest.current += 1;
    setSearchId(id);
  }

  async function loadHistory() {
    const request = ++latestHistoryRequest.current;
    const headers = getAuthHeaders(token);
    console.log("loadHistory - token:", token ? token.substring(0, 30) + "..." : "null");
    console.log("loadHistory - headers:", headers);
    const res = await fetch(`${API_BASE}/api/searches`, {
      headers: headers,
    });
    console.log("loadHistory - response status:", res.status);
    if (!res.ok) {
      throw new Error(`Could not load recent searches (${res.status})`);
    }
    const rows = (await res.json()) as SearchSummary[];
    if (request === latestHistoryRequest.current) {
      setHistory(rows);
    }
  }

  async function loadSearch(id: number, syncForm: boolean = false) {
    const request = activeSearchId.current === id ? ++latestSearchRequest.current : null;
    const res = await fetch(`${API_BASE}/api/searches/${id}`, {
      headers: getAuthHeaders(token),
    });
    if (!res.ok) {
      throw new Error(await res.text());
    }
    const body = (await res.json()) as SearchDetail;
    if (activeSearchId.current !== id || request === null) {
      return body;
    }
    if (syncForm) {
      setSearchName(body.name ?? "");
      if (body.site !== "manual_csv") {
        setUrl(body.url);
      }
      setMinPrice(body.min_price !== null ? String(body.min_price) : "");
      setMaxPrice(body.max_price !== null ? String(body.max_price) : "");
      setMaxItems(body.max_items);
      setPriceSortOrder(body.price_sort_order);
      setKeywords(body.keywords ?? "");
    }
    if (request === latestSearchRequest.current) {
      setSearch(body);
      setSelectedLotId((current) =>
        body.lots.length > 0 && !body.lots.some((lot) => lot.id === current) ? body.lots[0].id : current
      );
    }
    return body;
  }

  useEffect(() => {
    if (!token) {
      return;
    }
    console.log("Loading history with token...");
    loadHistory().catch((err: unknown) => {
      const errorMsg = err instanceof Error ? err.message : "Could not load recent searches";
      console.error("Error loading history:", errorMsg);
      setError(errorMsg);
    });
  }, [token]);

  useEffect(() => {
    if (!searchId || !token) {
      return;
    }
    const currentSearchId = searchId;
    const source = new EventSource(`${API_BASE}/api/events/${currentSearchId}?token=${encodeURIComponent(token)}`);
    const refresh = () => {
      loadSearch(currentSearchId)
        .then((body) => {
          if (body.status === "done" || body.status === "failed") {
            source.close();
          }
        })
        .catch((err: unknown) => {
          setError(err instanceof Error ? err.message : "Could not refresh search");
        });
      loadHistory().catch((err: unknown) => {
        setError(err instanceof Error ? err.message : "Could not load recent searches");
      });
    };

    source.onopen = refresh;
    source.onmessage = refresh;
    source.addEventListener("progress", refresh);
    source.addEventListener("lot_researched", refresh);
    source.addEventListener("done", refresh);
    source.onerror = refresh;
    return () => source.close();
  }, [searchId]);

  const sortedLots = useMemo(() => {
    if (!search) {
      return [];
    }
    const getSortValue = (lot: Lot): string | number => {
      switch (sortField) {
        case "lot": {
          const raw = lot.lot_number ?? "";
          const n = Number.parseInt(raw.replace(/\D+/g, ""), 10);
          return Number.isNaN(n) ? raw.toLowerCase() : n;
        }
        case "title":
          return lot.title.toLowerCase();
        case "bid":
          return lot.current_bid ?? -1;
        case "quick_bid":
          return lot.opening_bid ?? -1;
        case "low":
          return lot.latest_research?.low ?? -1;
        case "high":
          return lot.latest_research?.high ?? -1;
        case "median":
          return lot.latest_research?.median ?? -1;
        case "confidence":
          return lot.latest_research?.confidence ?? -1;
        case "margin":
        default:
          return (lot.latest_research?.median ?? -1) - (lot.current_bid ?? 0);
      }
    };

    return [...search.lots].sort((a, b) => {
      const aValue = getSortValue(a);
      const bValue = getSortValue(b);

      if (typeof aValue === "string" && typeof bValue === "string") {
        const cmp = aValue.localeCompare(bValue);
        return sortDirection === "asc" ? cmp : -cmp;
      }
      const cmp = Number(aValue) - Number(bValue);
      return sortDirection === "asc" ? cmp : -cmp;
    });
  }, [search, sortDirection, sortField]);

  const selectedLot = useMemo(() => {
    if (!search) {
      return null;
    }
    if (selectedLotId === null) {
      return search.lots[0] ?? null;
    }
    return search.lots.find((lot) => lot.id === selectedLotId) ?? search.lots[0] ?? null;
  }, [search, selectedLotId]);

  function onSort(field: SortField) {
    if (field === sortField) {
      setSortDirection((prev) => (prev === "asc" ? "desc" : "asc"));
      return;
    }
    setSortField(field);
    setSortDirection("asc");
  }

  function sortLabel(field: SortField, label: string) {
    if (sortField !== field) {
      return label;
    }
    return `${label} ${sortDirection === "asc" ? "↑" : "↓"}`;
  }

  function canDeleteSearch(status: string) {
    return !["queued", "fetching", "researching"].includes(status);
  }

  const isSearchInProgress = search ? ["queued", "fetching", "researching"].includes(search.status) : false;

  async function submit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setIsSubmitting(true);
    try {
      const res = await fetch(`${API_BASE}/api/searches`, {
        method: "POST",
        headers: { "Content-Type": "application/json", ...getAuthHeaders(token) },
        body: JSON.stringify({
          name: searchName.trim() || null,
          url,
          min_price: minPrice ? Number(minPrice) : null,
          max_price: maxPrice ? Number(maxPrice) : null,
          max_items: maxItems,
          price_sort_order: priceSortOrder,
          keywords: keywords || null,
          include_sold_items: includeSoldItems,
        }),
      });
      if (!res.ok) {
        throw new Error(await res.text());
      }
      const body = (await res.json()) as { search_id: number };
      selectSearch(body.search_id);
      await loadSearch(body.search_id, true);
      await loadHistory();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Search failed");
    } finally {
      setIsSubmitting(false);
    }
  }

  async function deleteSearch(id: number) {
    setError(null);
    try {
      const res = await fetch(`${API_BASE}/api/searches/${id}`, {
        method: "DELETE",
        headers: getAuthHeaders(token),
      });
      if (!res.ok) {
        throw new Error(await res.text());
      }
      if (activeSearchId.current === id) {
        selectSearch(null);
        setSearch(null);
      }
      await loadHistory();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Delete failed");
    }
  }

  async function importCsvLots() {
    if (!csvFile) {
      setError("Select a CSV file first.");
      return;
    }
    setError(null);
    setIsImporting(true);
    try {
      const formData = new FormData();
      formData.append("file", csvFile);
      formData.append("name", searchName.trim() || "Manual CSV Import");
      if (minPrice) {
        formData.append("min_price", minPrice);
      }
      if (maxPrice) {
        formData.append("max_price", maxPrice);
      }
      formData.append("max_items", String(maxItems));
      formData.append("price_sort_order", priceSortOrder);
      if (keywords.trim()) {
        formData.append("keywords", keywords.trim());
      }

      const res = await fetch(`${API_BASE}/api/searches/import-csv`, {
        method: "POST",
        headers: getAuthHeaders(token),
        body: formData,
      });
      if (!res.ok) {
        throw new Error(await res.text());
      }
      const body = (await res.json()) as { search_id: number };
      selectSearch(body.search_id);
      await loadSearch(body.search_id, true);
      await loadHistory();
    } catch (err) {
      setError(err instanceof Error ? err.message : "CSV import failed");
    } finally {
      setIsImporting(false);
    }
  }

  function downloadCsvTemplate() {
    const rows = [
      [
        "title",
        "lot_number",
        "current_bid",
        "opening_bid",
        "estimate_low",
        "estimate_high",
        "image_url",
        "lot_url",
        "description",
        "currency",
      ],
      [
        "Gold Ring 14k",
        "101",
        "450.00",
        "400.00",
        "500.00",
        "700.00",
        "https://images.example.com/lot-101.jpg",
        "https://auction.example.com/lot-101",
        "Vintage 14k gold ring with hallmark.",
        "CAD",
      ],
      [
        "Diamond Pendant",
        "102",
        "999.99",
        "800.00",
        "1000.00",
        "1500.00",
        "https://images.example.com/lot-102.jpg",
        "https://auction.example.com/lot-102",
        "Round brilliant pendant in white gold setting.",
        "USD",
      ],
    ];

    const csv = rows
      .map((cols) => cols.map((col) => `"${String(col).replace(/"/g, '""')}"`).join(","))
      .join("\n");

    const blob = new Blob([csv], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = "auction_scout_lot_template.csv";
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    URL.revokeObjectURL(url);
  }

  async function rerunWithImage(lotId: number) {
    if (!search) {
      return;
    }
    setError(null);
    setRerunLotId(lotId);
    try {
      const res = await fetch(`${API_BASE}/api/lots/${lotId}/research`, {
        method: "POST",
        headers: { "Content-Type": "application/json", ...getAuthHeaders(token) },
        body: JSON.stringify({ use_image: true }),
      });
      if (!res.ok) {
        throw new Error(await res.text());
      }
      await loadSearch(search.id);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Image rerun failed");
    } finally {
      setRerunLotId(null);
    }
  }

  async function setComparableDecision(comparableId: number, decision: "pending" | "accepted" | "rejected") {
    if (!search) {
      return;
    }
    setDecisionBusyId(comparableId);
    setError(null);
    try {
      const res = await fetch(`${API_BASE}/api/comparables/${comparableId}/decision`, {
        method: "POST",
        headers: { "Content-Type": "application/json", ...getAuthHeaders(token) },
        body: JSON.stringify({ decision }),
      });
      if (!res.ok) {
        throw new Error(await res.text());
      }
      await loadSearch(search.id);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not save decision");
    } finally {
      setDecisionBusyId(null);
    }
  }

  function findComparableForValue(lot: Lot, value: number | null, mode: "min" | "max" | "closest"): Comparable | null {
    if (value === null) {
      return null;
    }
    const comparables = lot.latest_research?.comparables ?? [];
    if (comparables.length === 0) {
      return null;
    }
    if (mode === "min") {
      return comparables.reduce((best, cur) => (cur.price < best.price ? cur : best));
    }
    if (mode === "max") {
      return comparables.reduce((best, cur) => (cur.price > best.price ? cur : best));
    }
    return comparables.reduce((best, cur) =>
      Math.abs(cur.price - value) < Math.abs(best.price - value) ? cur : best
    );
  }

  function renderMetricCell(lot: Lot, value: number | null, mode: "min" | "max" | "closest") {
    if (value === null) {
      return "—";
    }
    const comparable = findComparableForValue(lot, value, mode);
    if (!comparable?.url) {
      return value;
    }
    return (
      <a href={comparable.url} target="_blank" rel="noreferrer" title={`${comparable.source}: ${comparable.title}`}>
        {value}
      </a>
    );
  }

  function hasAutoImageRecheck(research: Research | null): boolean {
    if (!research?.warning) {
      return false;
    }
    return research.warning.toLowerCase().includes("auto image recheck applied");
  }

  function renderBand(label: string, band: ValuationBand | null | undefined) {
    if (!band) {
      return (
        <div className="band-row" key={label}>
          <span className="band-label">{label}</span>
          <span>—</span>
        </div>
      );
    }
    return (
      <div className="band-row" key={label}>
        <span className="band-label">{label}</span>
        <span>
          {band.low.toFixed(2)} - {band.high.toFixed(2)} CAD (median {band.median.toFixed(2)}, n={band.sample_size})
        </span>
      </div>
    );
  }

  if (!token) {
    return <Login onLogin={handleLogin} apiBase={API_BASE} />;
  }

  return (
    <div className="page">
      <div className="header">
        <h1>Auction Scout</h1>
        <button className="logout-btn" onClick={handleLogout}>Log Out</button>
      </div>
      {error && <div style={{ padding: "1rem", background: "#ffe6e6", color: "#c00", borderRadius: "4px", margin: "1rem 0" }}>
        <strong>Error:</strong> {error}
      </div>}
      <form onSubmit={submit} className="search-form">
        <input className="url-input" value={url} onChange={(e) => setUrl(e.target.value)} placeholder="Auction URL" required />
        <div className="criteria-row">
          <input value={searchName} onChange={(e) => setSearchName(e.target.value)} placeholder="Search name (optional)" />
          <input value={minPrice} onChange={(e) => setMinPrice(e.target.value)} placeholder="Min price" />
          <input value={maxPrice} onChange={(e) => setMaxPrice(e.target.value)} placeholder="Max price" />
          <input
            type="number"
            min={1}
            max={200}
            value={maxItems}
            onChange={(e) => setMaxItems(Number(e.target.value))}
            placeholder="Max lots"
          />
          <select value={priceSortOrder} onChange={(e) => setPriceSortOrder(e.target.value as "asc" | "desc")}>
            <option value="asc">Price: low to high</option>
            <option value="desc">Price: high to low</option>
          </select>
          <input value={keywords} onChange={(e) => setKeywords(e.target.value)} placeholder="Keywords (comma-separated)" />
          <button type="submit" disabled={isSubmitting}>{isSubmitting ? "Searching..." : "Search"}</button>
        </div>
        <div className="checkbox-row">
          <label>
            <input
              type="checkbox"
              checked={includeSoldItems}
              onChange={(e) => setIncludeSoldItems(e.target.checked)}
            />
            Include sold items in search
          </label>
        </div>
      </form>
      <div className="import-box" hidden>
        <label htmlFor="csv-import" className="import-label">Import lots from CSV</label>
        <div className="import-controls">
          <input
            id="csv-import"
            type="file"
            accept=".csv,text/csv"
            onChange={(e) => {
              const file = e.target.files?.[0] ?? null;
              setCsvFile(file);
            }}
          />
          <button type="button" onClick={() => { importCsvLots().catch(() => undefined); }} disabled={isImporting}>
            {isImporting ? "Importing..." : "Import CSV"}
          </button>
          <button type="button" className="secondary-btn" onClick={downloadCsvTemplate}>
            Download template
          </button>
        </div>
        <p className="import-help">
          Required: title. Optional: lot_number, current_bid, opening_bid, estimate_low, estimate_high, image_url,
          lot_url, description, currency, buyers_premium_pct, ends_at.
        </p>
      </div>
      {error && <p className="error">{error}</p>}
      {search && (
        <section>
          <h2>
            {search.name ? `${search.name} · ` : ""}
            Search #{search.id} · {search.site} · {search.status} ({search.progress_done}/{search.progress_total})
          </h2>
          <p className="filters-summary">
            Filters used: min {search.min_price ?? "—"} · max {search.max_price ?? "—"} · max results {search.max_items}
            {" · "}price order {search.price_sort_order} · keywords {search.keywords || "—"}
          </p>
          {isSearchInProgress && (
            <div className="progress-indicator" role="status" aria-live="polite">
              <span className="progress-spinner" aria-hidden="true"></span>
              <span>Search in progress…</span>
            </div>
          )}
          {search.warning && <p className="warn">{search.warning}</p>}
          {search.error && <p className="error">{search.error}</p>}
          <table>
            <thead>
              <tr>
                <th><button type="button" className="sort-btn" onClick={() => onSort("lot")}>{sortLabel("lot", "Lot")}</button></th>
                <th><button type="button" className="sort-btn" onClick={() => onSort("title")}>{sortLabel("title", "Title")}</button></th>
                <th><button type="button" className="sort-btn" onClick={() => onSort("bid")}>{sortLabel("bid", "Bid (CAD)")}</button></th>
                <th><button type="button" className="sort-btn" onClick={() => onSort("quick_bid")}>{sortLabel("quick_bid", "Quick Bid (CAD)")}</button></th>
                <th><button type="button" className="sort-btn" onClick={() => onSort("low")}>{sortLabel("low", "Market low")}</button></th>
                <th><button type="button" className="sort-btn" onClick={() => onSort("high")}>{sortLabel("high", "Market high")}</button></th>
                <th><button type="button" className="sort-btn" onClick={() => onSort("median")}>{sortLabel("median", "Median")}</button></th>
                <th><button type="button" className="sort-btn" onClick={() => onSort("confidence")}>{sortLabel("confidence", "Confidence")}</button></th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {sortedLots.map((lot) => (
                <tr key={lot.id} className={selectedLot?.id === lot.id ? "row-selected" : ""}>
                  <td>{lot.lot_number ?? "—"}</td>
                  <td>
                    {lot.lot_url ? (
                      <a href={lot.lot_url} target="_blank" rel="noreferrer">
                        {lot.title}
                      </a>
                    ) : (
                      lot.title
                    )}
                  </td>
                  <td>{lot.current_bid ?? "—"}</td>
                  <td>{lot.opening_bid ?? "—"}</td>
                  <td>{renderMetricCell(lot, lot.latest_research?.low ?? null, "min")}</td>
                  <td>{renderMetricCell(lot, lot.latest_research?.high ?? null, "max")}</td>
                  <td>{renderMetricCell(lot, lot.latest_research?.median ?? null, "closest")}</td>
                  <td>
                    {lot.latest_research ? (
                      <div className="confidence-cell">
                        <span>{`${Math.round(lot.latest_research.confidence * 100)}%`}</span>
                        {hasAutoImageRecheck(lot.latest_research) && (
                          <span className="auto-image-badge" title="Auto image recheck contributed to this pricing run.">
                            image boosted
                          </span>
                        )}
                      </div>
                    ) : (
                      "—"
                    )}
                  </td>
                  <td>
                    <div className="actions-inline">
                      <button
                        type="button"
                        className="secondary-btn"
                        onClick={() => setSelectedLotId(lot.id)}
                      >
                        Review
                      </button>
                      <button
                        type="button"
                        disabled={rerunLotId === lot.id}
                        onClick={() => {
                          rerunWithImage(lot.id).catch(() => undefined);
                        }}
                      >
                        {rerunLotId === lot.id ? "Running..." : "Image recheck"}
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </section>
      )}
      {selectedLot?.latest_research && (
        <section className="research-panel">
          <h2>Price Research Review: {selectedLot.title}</h2>
          <p className="filters-summary">
            Query: {selectedLot.latest_research.query_text} · confidence {Math.round(selectedLot.latest_research.confidence * 100)}%
          </p>
          {selectedLot.latest_research.warning && <p className="warn">{selectedLot.latest_research.warning}</p>}

          <div className="panel-grid">
            <div className="panel-card">
              <h3>Identity Snapshot</h3>
              <div className="band-row"><span className="band-label">Lot title</span><span>{selectedLot.title}</span></div>
              <div className="band-row"><span className="band-label">Current bid</span><span>{selectedLot.current_bid ?? "—"}</span></div>
              <div className="band-row"><span className="band-label">Quick bid</span><span>{selectedLot.opening_bid ?? "—"}</span></div>
              <div className="band-row"><span className="band-label">Auto image recheck</span><span>{hasAutoImageRecheck(selectedLot.latest_research) ? "Yes" : "No"}</span></div>
            </div>

            <div className="panel-card">
              <h3>Valuation</h3>
              {selectedLot.latest_research.valuation ? (
                <>
                  {renderBand("New retail", selectedLot.latest_research.valuation.new_retail)}
                  {renderBand("Used market", selectedLot.latest_research.valuation.used_market)}
                  {renderBand("Completed sales", selectedLot.latest_research.valuation.completed_sales)}
                  <div className="band-row"><span className="band-label">Expected resale</span><span>{selectedLot.latest_research.valuation.expected_resale_value ?? "—"}</span></div>
                  <div className="band-row"><span className="band-label">Max total acquisition</span><span>{selectedLot.latest_research.valuation.max_total_acquisition_cost ?? "—"}</span></div>
                  <div className="band-row"><span className="band-label">Recommended max hammer bid</span><span>{selectedLot.latest_research.valuation.max_recommended_hammer_bid ?? "—"}</span></div>
                  <div className="band-row"><span className="band-label">Confidence</span><span>{selectedLot.latest_research.valuation.confidence_label}</span></div>
                  <div className="band-row"><span className="band-label">Evidence count</span><span>{selectedLot.latest_research.valuation.evidence_count}</span></div>
                </>
              ) : (
                <p className="filters-summary">No valuation available yet.</p>
              )}
            </div>
          </div>

          <div className="panel-card">
            <h3>Comparables Review</h3>
            <table>
              <thead>
                <tr>
                  <th>Source</th>
                  <th>Title</th>
                  <th>Price</th>
                  <th>Type</th>
                  <th>Decision</th>
                  <th>Reasons</th>
                  <th>Review</th>
                </tr>
              </thead>
              <tbody>
                {selectedLot.latest_research.comparables.map((comp) => (
                  <tr key={comp.id}>
                    <td>{comp.source}</td>
                    <td>
                      <a href={comp.url} target="_blank" rel="noreferrer">{comp.title}</a>
                    </td>
                    <td>
                      {comp.price.toFixed(2)} {comp.currency}
                    </td>
                    <td>{comp.price_type ?? "unknown"}</td>
                    <td>
                      <div>{comp.match_decision ?? "pending"}</div>
                      <div className="mini-note">score {comp.match_score ?? "—"}</div>
                    </td>
                    <td>
                      <div className="reasons-cell">{(comp.match_reasons ?? []).join("; ") || "—"}</div>
                      {(comp.conflict_reasons ?? []).length > 0 && (
                        <div className="warn reasons-cell">conflicts: {(comp.conflict_reasons ?? []).join("; ")}</div>
                      )}
                    </td>
                    <td>
                      <div className="actions-inline">
                        <button
                          type="button"
                          className="accept-btn"
                          disabled={decisionBusyId === comp.id || comp.user_decision === "accepted"}
                          onClick={() => {
                            setComparableDecision(comp.id, "accepted").catch(() => undefined);
                          }}
                        >
                          Accept
                        </button>
                        <button
                          type="button"
                          className="reject-btn"
                          disabled={decisionBusyId === comp.id || comp.user_decision === "rejected"}
                          onClick={() => {
                            setComparableDecision(comp.id, "rejected").catch(() => undefined);
                          }}
                        >
                          Reject
                        </button>
                        <button
                          type="button"
                          className="secondary-btn"
                          disabled={decisionBusyId === comp.id || comp.user_decision === "pending"}
                          onClick={() => {
                            setComparableDecision(comp.id, "pending").catch(() => undefined);
                          }}
                        >
                          Clear
                        </button>
                      </div>
                      <div className="mini-note">review status: {comp.user_decision ?? "pending"}</div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}
      <section>
        <h2>Recent searches</h2>
        <ul>
          {history.map((s) => (
            <li key={s.id}>
              <div className="history-row">
                <button onClick={() => {
                  setError(null);
                  selectSearch(s.id);
                  loadSearch(s.id, true).catch((err: unknown) => {
                    setError(err instanceof Error ? err.message : "Could not load search");
                  });
                }}>
                  {s.name ? `${s.name} · ` : ""}#{s.id} {s.site} {s.status} ({s.price_sort_order})
                </button>
                <button
                  type="button"
                  className="danger-btn"
                  disabled={!canDeleteSearch(s.status)}
                  title={canDeleteSearch(s.status) ? "Delete search" : "Search is still running"}
                  onClick={() => { deleteSearch(s.id).catch(() => undefined); }}
                >
                  Delete
                </button>
              </div>
            </li>
          ))}
        </ul>
      </section>
    </div>
  );
}
