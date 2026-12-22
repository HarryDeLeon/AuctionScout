# AuctionScout Google Lens investigation plan

**Status:** Ready to investigate with tooling. The Lens integration has been reviewed in code; instrumentation added for systematic tracing.

**Implemented tools:**
- `backend/app/research/debug.py` — LensTracer class for capturing pipeline events
- `backend/app/api/debug.py` — Debug endpoint `/api/debug/run-pipeline` for standalone testing
- `backend/investigate_lens.py` — CLI tool to run investigations and collect structured evidence

## Quick start

```bash
# Terminal 1: Start backend with tracing enabled
cd backend
export DEBUG_LENS_TRACE=1
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000

# Terminal 2: Run an investigation
cd backend
python investigate_lens.py \
  --title "Item you want to test" \
  --image-url "https://..." \
  --query "optional search keywords"
```

Output: Console summary + detailed JSON trace showing where comparables are lost.

## Goal

Explain why Chrome's **Search image with Google Lens** can show priced listings that AuctionScout's **Image recheck** does not. Find where relevant listings are lost before deciding what to change. Browser results are a reference for discovery, not ground truth: a visible price can belong to a different model, condition, or quantity, and an asking price is not evidence of a completed sale. Gemini chat is out of scope.

## Success criteria

- Identify at least 3 concrete auction lots where Chrome Lens finds priced matches but AuctionScout does not
- Trace each missing listing to its first drop point (source, extraction, selection, or display)
- Collect evidence supporting the smallest fix (adding a parser, adjusting a filter, or documenting a provider limitation)
- Add or update offline tests covering the gaps found

## Current behavior to verify

- The [dashboard](../frontend/src/App.tsx) offers a manual **Image recheck**. The [research pipeline](../backend/app/research/pipeline.py) can also trigger image search when a lot has an image and the text results are weak. A manual recheck runs image search when an image is available, but does not guarantee that image results are shown: the pipeline still chooses between the image and text results.
- The [Lens source](../backend/app/research/sources/google_lens_price_search.py) sends the stored image URL to SerpApi's `visual_matches` search when `SERPAPI_API_KEY` is configured, or uses the direct HTML path when the key is absent. It looks for prices in returned matches or on listing pages and returns at most eight candidates before pipeline filtering.
- Key filtering stages:
  - **Source caps:** Returns at most 8 results per search
  - **Pipeline matching:** Scoring and relevance filters in `matcher.py` and `scoring.py`
  - **Display selection:** The UI only shows top N comparables by relevance and price bands
  - **Deduplication:** URLs are deduped across sources; image duplicates of text results are hidden

## Investigation steps — Automated approach

### Phase 1: Setup instrumentation (backend)

1. **Enable detailed pipeline logging:**
   ```bash
   cd backend
   export DEBUG_LENS_TRACE=1  # or $env:DEBUG_LENS_TRACE=1 on Windows PowerShell
   python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
   ```
   - This enables detailed pipeline tracing to `backend/logs/lens-trace-*.json`
   - Logs: provider results count, extracted prices, filtering stages, final selection reasons

2. **Use the debug endpoint or CLI tool:**
   
   **Option A: Command-line tool (easiest)**
   ```bash
   cd backend
   python investigate_lens.py \
     --title "Exact item title from browser" \
     --image-url "https://..." \
     --query "optional search query"
   ```
   This saves a JSON report with the full trace and pipeline breakdown.

   **Option B: HTTP debug endpoint**
   ```bash
   curl -X POST http://127.0.0.1:8000/api/debug/run-pipeline \
     -H "Content-Type: application/json" \
     -d '{
       "title": "Item Title",
       "image_url": "https://...",
       "use_image": true
     }'
   ```
   Returns: comparables count, warnings, trace summary with provider→extraction→scoring flow.

### Phase 2: Example investigation workflow

**Step 1: Pick a test lot** where Chrome Lens shows priced results (optional)
- Find an auction lot with a clear image
- Note the title and image URL

**Step 2: Check Chrome Lens** (optional, for reference)
- Right-click image in Chrome → **Search image with Google Lens**
- Scan **Shopping** and **Products** tabs
- Note 3–5 listings with clear prices (title, URL, price)

**Step 3: Run AuctionScout image recheck**
```bash
# From backend directory:
python investigate_lens.py \
  --title "Exact title of the lot" \
  --image-url "https://..." \
  --query "optional keywords"
```

**Step 4: Interpret the trace**
- **Provider returned:** How many results the API (SerpApi or direct) returned
- **After extraction:** How many had parseable prices
- **After scoring:** How many passed relevance filters
- **Final shown:** What the UI displays

If `provider_returned > final_shown`, there's a gap to investigate.

### Phase 3: Trace and compare

Run the same image through AuctionScout and compare:
1. **Did the provider return the same listing?**
   - Check backend logs for the URL in `provider_results`
   - If missing: provider limitation or region mismatch (stop here)
   - If present: continue to step 2

2. **Did the source extract a price?**
   - Check logs for `extraction_stage` entries
   - If price was `None`: parser doesn't recognize the format or page fetch failed
   - If price exists: continue to step 3

3. **Did the pipeline include it in results?**
   - Check logs for `scoring_stage` entries
   - If score is very low or entry is filtered: similarity, relevance, or dedup rule applied
   - If included: continue to step 4

4. **Why isn't it shown in the UI?**
   - Is it a duplicate of a text result? (Dedup keeps text, hides image)
   - Is it below the UI cutoff (top N by score)?
   - Did matching rules exclude it? (see `matcher.py` score thresholds)

### Phase 4: Fix and verify

After identifying the drop point:
- **If source/extraction:** Add a price regex pattern or fix HTML parsing (add test fixture)
- **If filtering/scoring:** Adjust thresholds or add separate image-results panel (requires spec)
- **If provider limitation:** Document and close (no code change)

Rerun the same 3–5 lots with the fix and compare recovered results.

## Evidence tracking template

For each investigation run, create a JSON file: `investigation-results-YYYYMMDD.json`:

```json
{
  "date": "2026-12-22",
  "environment": {
    "serpapi_key": "configured|absent",
    "backend_debug": true
  },
  "test_lots": [
    {
      "lot_id": "test-1",
      "title": "...",
      "image_url": "...",
      "browser_lens_matches": [
        {"title": "...", "url": "...", "price": 123, "currency": "CAD"}
      ],
      "app_results": {
        "provider_returned": 8,
        "extracted_prices": 6,
        "filtered_by_score": 2,
        "shown_in_ui": 4
      },
      "gaps": [
        {
          "browser_title": "...",
          "browser_url": "...",
          "drop_stage": "extraction|scoring|display",
          "reason": "price_pattern_not_recognized|score_too_low|deduped"
        }
      ]
    }
  ],
  "summary": {
    "total_browser_matches": 15,
    "app_recovered": 12,
    "gap_percent": 20,
    "top_drop_stage": "extraction",
    "recommended_fix": "Add regex pattern for price format X"
  }
}
```

## Verification after fix

Rerun the same 3–5 lots:
- Compare recovered results before and after
- Ensure no duplicate or false-positive prices
- Verify CAD normalization still works
- Check that text and image results are properly deduped

## Testing

Add focused offline tests to cover any parsing changes:

```powershell
# From backend directory:
python -m pytest tests/test_google_lens_price_source.py tests/test_pipeline_auto_image_recheck.py -m "not live" -v
```

If parsing changes are made:
1. Add a sanitized HTML fixture under `backend/tests/fixtures/html/lens-*.html`
2. Add a corresponding test case in `test_google_lens_price_source.py` parsing that fixture
3. Document the original URL and what price/format was recovered
