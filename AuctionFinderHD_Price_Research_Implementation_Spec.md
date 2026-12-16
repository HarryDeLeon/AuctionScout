# AuctionFinderHD --- Reliable Product Price Research & Matching

## Purpose

Improve the existing Python **AuctionFinderHD** application so it can
research auction lots and produce reliable, explainable price
comparisons.

The central problem is that ordinary web searches often return products
that look similar in their titles but are not genuinely comparable. The
application must therefore treat this as a **product identification,
candidate retrieval, product matching, and valuation** problem---not
simply a keyword-search problem.

## Primary objective

Given an auction lot URL or its title, description, and available
photos, the application should:

1.  Identify the exact product as accurately as possible.
2.  Extract its manufacturer, model/part number, UPC, and technical
    specifications.
3.  Search multiple independent sources for exact products and
    defensible comparables.
4.  Verify and score each candidate against the auction item.
5.  Separate new retail asking prices from used-market asking prices and
    completed-sale evidence.
6.  Normalize prices into CAD and make shipping, taxes, condition, and
    buyer premiums visible.
7.  Produce a transparent valuation with confidence, evidence, and a
    recommended maximum auction bid.
8.  Preserve source URLs, retrieval dates, and match explanations so a
    human can audit the result.

The application must prefer a small number of high-quality matches over
a large number of weak matches.

------------------------------------------------------------------------

## Example auction item for development and testing

Auction lot:

`https://urbanauctions.ca/Event/LotDetails/172965308/NEW-MILWAUKEE-SDS-MAX-CORE-CONCRETE-BIT-4x1138`

Description indicates:

-   Brand: Milwaukee
-   Product: SDS-Max concrete core bit
-   Diameter: 4 inches
-   Length: 11-3/8 inches
-   Condition stated by auction: New

A prior research pass suggested the likely manufacturer part number may
be **48-20-5432**, with UPC **045242315604**. Treat these identifiers as
**unverified hypotheses until confirmed against the auction lot,
manufacturer documentation, packaging, or another authoritative
source**. Do not hard-code them as facts.

The exact model matters. A different Milwaukee core bit, a different
shank system, a diamond core bit, or a generic bit should not be treated
as an exact match.

The auction's buyer premium was described as 17% in the prior example.
Make the premium configurable per auction and verify it from the
lot/event details rather than assuming it is always 17%.

------------------------------------------------------------------------

## Architectural principles

### 1. Separate retrieval from matching

Search providers retrieve candidate pages. They do not determine whether
a candidate is comparable.

The matching engine must independently evaluate each candidate using
structured attributes and explicit rules.

### 2. Separate product identity from condition

Two listings may be the same manufacturer model but have different
conditions. Product identity and condition must be represented
separately.

Examples of condition:

-   New
-   Open box
-   Used --- excellent
-   Used --- good
-   Used --- fair
-   Refurbished
-   For parts / damaged
-   Unknown

### 3. Separate price types

Never combine these without labeling them:

-   Current new-retail asking price
-   Current used asking price
-   Completed/sold transaction price
-   Manufacturer suggested retail price (MSRP)
-   Auction hammer price
-   Estimated resale value

A listing's asking price is not evidence that the product actually sells
for that amount.

### 4. Preserve evidence and explain decisions

Every candidate should retain its source URL, provider, retrieval
timestamp, displayed price, currency, condition, extracted
specifications, match score, and reasons for inclusion or exclusion.

Do not invent missing information. Use `unknown` or `null`.

### 5. Use AI selectively

Use an LLM for unstructured text extraction and ambiguous cases. Use
deterministic Python rules for identifier comparisons, compatibility
checks, price arithmetic, currency conversion, and valuation
calculations.

The LLM must not be allowed to silently override hard product conflicts
or fabricate source data.

------------------------------------------------------------------------

## Proposed processing pipeline

``` text
Auction lot input
    |
    v
Auction page / description / photos extraction
    |
    v
Product identification
    |
    v
Structured product specification + validation
    |
    v
Search query generation
    |
    v
Multi-provider candidate retrieval
    |
    v
URL and listing deduplication
    |
    v
Candidate page retrieval and field extraction
    |
    v
Hard-conflict checks + product match scoring
    |
    v
Human review for ambiguous candidates
    |
    v
Price normalization and source classification
    |
    v
Retail / used / sold-price analysis
    |
    v
Auction cost and maximum-bid calculation
    |
    v
Evidence-backed valuation report
```

------------------------------------------------------------------------

## Suggested Python project structure

Adapt this structure to the repository's existing conventions. Do not
reorganize or rewrite the project unnecessarily.

``` text
AuctionFinderHD/
├── app.py
├── models/
│   ├── auction_item.py
│   ├── product_identity.py
│   ├── product_candidate.py
│   ├── price_observation.py
│   └── valuation.py
├── services/
│   ├── auction_lot_parser.py
│   ├── product_identifier.py
│   ├── query_builder.py
│   ├── search_orchestrator.py
│   ├── candidate_extractor.py
│   ├── candidate_deduplicator.py
│   ├── product_matcher.py
│   ├── price_normalizer.py
│   ├── valuation_engine.py
│   └── auction_cost_calculator.py
├── providers/
│   ├── base_search_provider.py
│   ├── web_search_provider.py
│   ├── retailer_provider.py
│   └── marketplace_provider.py
├── repositories/
│   └── research_repository.py
├── tests/
│   ├── test_product_identifier.py
│   ├── test_query_builder.py
│   ├── test_product_matcher.py
│   ├── test_candidate_deduplicator.py
│   ├── test_price_normalizer.py
│   ├── test_valuation_engine.py
│   └── test_auction_cost_calculator.py
└── PROJECT_SPEC.md
```

Before making changes, inspect the existing repository, its
architecture, dependencies, data models, UI, and tests. Reuse existing
abstractions where sensible. Do not assume the proposed structure
already exists.

------------------------------------------------------------------------

## Data models

Use typed models (preferably Pydantic if already installed or
appropriate for the project). Validate units and values. Keep raw source
data separate from normalized fields.

### Product identity

Suggested fields:

``` python
{
    "brand": "Milwaukee",
    "manufacturer_part_number": None,
    "upc": None,
    "product_name": "SDS-Max concrete core bit",
    "product_category": "concrete_core_bit",
    "diameter": {
        "value": 4,
        "unit": "inch"
    },
    "overall_length": {
        "value": 11.375,
        "unit": "inch"
    },
    "shank_type": "SDS-Max",
    "cutting_technology": None,
    "material": None,
    "condition": "new",
    "identifiers_verified": False,
    "extraction_notes": []
}
```

The values above are an example. Only populate a field when supported by
the auction listing or reliable evidence. Distinguish overall length
from drilling depth and other dimensions.

### Candidate listing

Suggested fields:

``` python
{
    "source_name": "Example Retailer",
    "source_type": "retailer",
    "source_url": "https://example.com/product",
    "retrieved_at": "ISO-8601 timestamp",
    "title": "Listing title",
    "brand": None,
    "manufacturer_part_number": None,
    "upc": None,
    "product_category": None,
    "diameter": None,
    "overall_length": None,
    "shank_type": None,
    "condition": "unknown",
    "price": None,
    "currency": None,
    "shipping_price": None,
    "availability": "unknown",
    "price_type": "asking",
    "extracted_attributes": {},
    "raw_evidence": [],
    "match_score": None,
    "match_decision": "pending",
    "match_reasons": [],
    "conflict_reasons": []
}
```

Use enums for controlled fields such as `condition`, `source_type`,
`price_type`, and `match_decision`.

### Price observation

A price observation should be immutable historical evidence, rather than
overwriting a prior observation when a retailer changes its price.

Include:

-   Product/candidate reference
-   Source URL
-   Observation timestamp
-   Price amount
-   Currency
-   Price type
-   Condition
-   Shipping, if known
-   Tax inclusion status, if known
-   Availability status
-   Whether the observation is verified

------------------------------------------------------------------------

## Product identification

Create a service that converts the auction title, description, and
available image-derived information into a structured product identity.

### Extraction rules

1.  Extract explicit brand and model/part numbers.
2.  Extract UPC/EAN/GTIN when visible or stated.
3.  Extract dimensions and units.
4.  Extract compatibility attributes, such as shank type.
5.  Identify condition from the auction description, but retain
    uncertainty.
6.  Preserve the original title and description.
7.  Record which source supports each extracted attribute.
8.  Do not infer a model number solely because a search result looks
    similar.

### Validation

-   Normalize whitespace, punctuation, case, and common unit
    representations.
-   Preserve the original identifier alongside its normalized form.
-   Validate UPC length/check digit where appropriate.
-   Do not treat a malformed or uncertain identifier as an exact match.
-   If multiple possible model numbers exist, return alternatives and
    request review rather than selecting one silently.

------------------------------------------------------------------------

## Search strategy

Generate several independent queries from the structured product
identity.

For the Milwaukee example, once the identifiers have been verified,
possible query patterns include:

``` text
"48-20-5432"
"045242315604"
"Milwaukee 48-20-5432"
"Milwaukee 4 inch 11-3/8 SDS-Max core bit"
"Milwaukee carbide concrete core bit 4 inch SDS-Max"
"48-20-5432 used"
```

Do not issue a query containing an unverified model number as though it
were certain. Search both exact identifiers and descriptive
specifications.

### Search provider requirements

Use provider APIs or documented integrations rather than scraping
search-engine result HTML.

Evaluate providers for:

-   Canadian and US coverage
-   Exact identifier search quality
-   Structured result fields
-   Rate limits and quotas
-   Cost per search
-   Terms of service
-   Data freshness
-   Commercial-use restrictions

Potential providers to investigate (verify current availability, terms,
and pricing before implementation):

-   A supported web search API, such as a currently available Bing
    search offering or another provider.
-   SerpAPI or a comparable search-results API.
-   eBay Browse API for marketplace listings, subject to its API
    capabilities and terms.
-   Retailer APIs or feeds where available.

Do not assume a provider offers completed-sale data. Confirm that
capability separately.

### Search orchestration

-   Execute independent query strategies.
-   Capture provider, query, retrieval time, and raw result metadata.
-   Deduplicate repeated URLs and duplicate listings.
-   Preserve multiple source observations where they represent genuinely
    distinct offers.
-   Apply timeouts, retries with backoff, rate limiting, and clear
    provider error handling.
-   Cache results where permitted.
-   Make providers replaceable through a common interface.
-   Do not make the entire research operation fail because one provider
    is unavailable.

------------------------------------------------------------------------

## Product matching engine

This is a core feature and should be deterministic, testable, and
explainable.

### Initial scoring proposal

  Attribute                          Suggested weight
  -------------------------------- ------------------
  Exact manufacturer part number                   40
  Exact UPC/GTIN                                   25
  Brand                                            10
  Product type                                     10
  Dimensions                                       10
  Technical compatibility                           5
  Total                                           100

This is a starting point, not a final truth. Calibrate weights using
manually labeled examples.

### Critical hard-conflict rules

A weighted score alone is not sufficient.

Examples:

-   A verified conflicting manufacturer part number prevents an
    exact-match classification.
-   A verified conflicting UPC prevents an exact-match classification.
-   SDS-Plus and SDS-Max must not be treated as interchangeable.
-   A diamond wet core bit must not be treated as an exact match for a
    carbide core bit.
-   A different diameter must be flagged as a specification mismatch.
-   Missing information is not the same as a confirmed match.
-   Similar title wording must never override a technical
    incompatibility.

Hard conflicts should either exclude the candidate from exact-match
pricing or place it in a separate related-product group.

### Suggested decisions

-   `exact_match`: identifiers and/or all required specifications
    support identity.
-   `strong_comparable`: no critical conflict; most relevant attributes
    agree.
-   `possible_comparable`: useful for human review, but insufficient
    evidence.
-   `related_product`: similar category but materially different
    specification.
-   `rejected`: incompatible or irrelevant.

Suggested score bands:

-   90--100: likely exact/near-exact, subject to hard-conflict rules.
-   75--89: strong comparable.
-   55--74: manual review.
-   Below 55: exclude from valuation.

The decision must include a human-readable explanation, such as:

``` text
Accepted as strong comparable:
- Brand matches.
- Diameter matches.
- Shank type matches.
- Manufacturer part number not found.
- Overall length is not stated, so exact identity cannot be confirmed.
```

Do not claim that a candidate is an exact match merely because it scores
above a threshold.

------------------------------------------------------------------------

## Price classification and normalization

### Price types

Use explicit values such as:

-   `new_retail_asking`
-   `used_asking`
-   `completed_sale`
-   `msrp`
-   `auction_hammer`
-   `unknown`

Do not combine these categories into one average.

### Currency

-   Store the original amount and currency.
-   Convert to CAD using a dated exchange rate from a reliable source.
-   Store the exchange rate and its timestamp/source.
-   Never silently assume USD is CAD.
-   Keep original-currency values available for audit.

### Additional costs

Where known, capture:

-   Shipping
-   Import/duty charges
-   Tax
-   Buyer premium
-   Platform fees

Avoid double-counting costs. Retail price comparisons should clearly
state whether shipping and tax are included.

### Outliers and duplicates

-   Deduplicate the same listing discovered through multiple queries.
-   Identify unusually high or low prices.
-   Do not automatically discard outliers without recording why.
-   Prefer robust statistics such as median and interquartile range over
    a simple mean.
-   Report sample size and price range.
-   Keep exact matches and related comparables in separate groups.

------------------------------------------------------------------------

## Valuation engine

Produce separate estimates for:

1.  New retail replacement value.
2.  Used-market value.
3.  Expected resale value for the auction item's actual condition.
4.  Maximum recommended auction bid.

The valuation must state the evidence supporting it and its limitations.

### Maximum-bid calculation

Make all assumptions configurable. A simplified structure is:

``` text
Maximum total acquisition cost
    = Estimated resale value
      - desired margin
      - expected resale costs
      - risk allowance

Maximum hammer bid
    = Maximum total acquisition cost
      / (1 + buyer premium rate)
```

This simplified formula excludes tax and other charges. Implement the
actual auction's premium and tax rules carefully, including whether tax
applies to the premium. Do not assume the rules are identical across
auction houses or provinces.

The UI should show the calculation line by line so the user can change
assumptions.

Do not provide a confident maximum bid when the underlying valuation has
insufficient evidence.

------------------------------------------------------------------------

## Confidence and evidence

Confidence should reflect evidence quality, not the LLM's subjective
confidence.

Possible factors:

-   Verified manufacturer part number
-   Verified UPC
-   Number of independent exact-match sources
-   Agreement among source specifications
-   Source quality and freshness
-   Number of genuine completed sales
-   Candidate condition certainty
-   Price dispersion

Use explainable confidence labels such as:

-   High
-   Medium
-   Low
-   Insufficient evidence

A high retail-match confidence does not imply high used-market valuation
confidence. Report these separately.

------------------------------------------------------------------------

## User interface requirements

Add a Price Research view or equivalent to the existing UI.

### Product identity panel

Show:

-   Brand
-   Product name
-   Manufacturer part number
-   UPC
-   Key specifications
-   Condition
-   Which fields are verified, inferred, or unknown

Allow a user to correct the identity and rerun research.

### Search results panel

For every candidate show:

-   Retailer/marketplace
-   Listing title
-   Price and currency
-   Price type
-   Condition
-   Match decision and score
-   Match explanation
-   Conflicting or missing specifications
-   Source URL
-   Date retrieved

Allow the user to accept or reject ambiguous comparisons. Persist those
decisions.

### Valuation panel

Show separate sections for:

-   New retail asking-price range
-   Used asking-price range
-   Completed-sale range (only if actual completed-sale evidence exists)
-   Estimated resale value
-   Evidence count
-   Confidence
-   Recommended maximum bid
-   Auction premium and tax assumptions

Clearly label estimates and unverified data. Do not display illustrative
or synthetic values as live research results.

------------------------------------------------------------------------

## Testing strategy

Create a labeled test dataset containing exact matches, strong
comparables, weak comparables, and false positives.

For the Milwaukee example, include test candidates such as:

1.  Same Milwaukee part number and UPC --- exact match.
2.  Same model but used condition --- same product identity, different
    condition.
3.  Milwaukee 4-inch SDS-Max bit with a different model --- possible
    comparable.
4.  Milwaukee 4-inch SDS-Plus bit --- technical conflict.
5.  Milwaukee 4-inch diamond wet core bit --- different technology.
6.  Generic 4-inch concrete core bit --- related product only.
7.  Similar title but different diameter --- reject or related product.

### Required automated tests

-   Identifier normalization and validation.
-   Exact model and UPC matching.
-   Conflicting identifier handling.
-   Dimension and unit normalization.
-   Shank compatibility checks.
-   Condition separation.
-   Duplicate listing detection.
-   USD-to-CAD conversion using a fixed test exchange rate.
-   Price-type separation.
-   Outlier handling.
-   Buyer premium and tax calculations.
-   Missing-data behavior.
-   Provider timeout and failure behavior.

Use mocked provider responses for deterministic tests. Unit tests must
not depend on live internet searches.

### Quality metrics

Measure at least:

-   Precision of `exact_match` decisions.
-   Precision of `strong_comparable` decisions.
-   False-positive rate.
-   Percentage of candidates with verified identifiers.
-   Valuation error against manually verified completed sales, where
    available.

For this application, false positives are especially costly. Optimize
for precision before recall: it is better to miss a weak comparison than
to include a misleading one in the valuation.

------------------------------------------------------------------------

## Non-functional requirements

-   Keep API keys and credentials in environment variables or a secrets
    manager.
-   Never commit credentials.
-   Respect provider rate limits and terms of service.
-   Use structured logging.
-   Record provider errors without exposing secrets.
-   Add timeouts and bounded retries.
-   Cache responsibly.
-   Make all provider integrations replaceable.
-   Keep business logic independent from the UI.
-   Use type hints and clear interfaces.
-   Add tests before changing existing behavior.
-   Preserve existing application functionality.
-   Do not introduce unnecessary infrastructure or dependencies.

------------------------------------------------------------------------

## Implementation plan

Implement incrementally. Do not attempt a full rewrite.

### Phase 0 --- Repository assessment

1.  Inspect the current repository and read its project documentation.
2.  Identify the current UI framework, models, services, search
    implementation, persistence, and tests.
3.  Run the existing test suite and record the baseline.
4.  Identify the smallest safe integration points.
5.  Present a short implementation plan before modifying files.

### Phase 1 --- Product identity

1.  Define or adapt structured product identity models.
2.  Extract identifiers and specifications from auction descriptions.
3.  Track verification status and evidence.
4.  Add validation and unit tests.

### Phase 2 --- Search improvements

1.  Implement query generation from structured identity.
2.  Introduce a provider interface.
3.  Add exact identifier and descriptive searches.
4.  Normalize and deduplicate search candidates.
5.  Add provider error handling and tests.

### Phase 3 --- Matching engine

1.  Implement deterministic attribute comparison.
2.  Add hard-conflict rules.
3.  Add explainable scores and decisions.
4.  Build the labeled test dataset.
5.  Measure false positives and adjust thresholds.

### Phase 4 --- Price evidence

1.  Extract price, currency, condition, and price type.
2.  Preserve source and retrieval metadata.
3.  Normalize currency.
4.  Separate retail, used asking, and completed-sale evidence.
5.  Add robust summary statistics.

### Phase 5 --- Valuation and auction economics

1.  Calculate separate market-value estimates.
2.  Add configurable auction premium and tax rules.
3.  Calculate maximum bid with visible assumptions.
4.  Add confidence and evidence sufficiency checks.

### Phase 6 --- UI and persistence

1.  Add the Price Research view.
2.  Display evidence and match explanations.
3.  Allow human approval/rejection of ambiguous candidates.
4.  Persist research observations and user decisions.
5.  Add an end-to-end test using mocked providers.

------------------------------------------------------------------------

## Instructions to the coding AI

Act as a senior Python software architect and implementation engineer.

Before coding:

1.  Inspect the existing repository rather than assuming its structure.
2.  Read existing project specifications and tests.
3.  Explain the current search workflow and why it may produce poor
    comparisons.
4.  Identify which parts of this specification can reuse existing code.
5.  Propose a phased implementation with files to add or change.
6.  Identify external APIs that require credentials, costs, or approval.
    Do not invent API capabilities.

During implementation:

-   Work in small, reviewable increments.
-   Preserve existing behavior.
-   Prefer simple, maintainable Python over unnecessary abstractions.
-   Use deterministic logic for matching and calculations.
-   Use LLMs for extraction and genuinely ambiguous reasoning, with
    validated structured outputs.
-   Add unit tests for every important business rule.
-   Do not use live web calls in unit tests.
-   Do not fabricate prices, listings, model numbers, UPCs, or completed
    sales.
-   Do not mark a product as an exact match without sufficient evidence.
-   Document assumptions and limitations.
-   Run relevant tests after each phase and report the actual results.

At the end of each phase, report:

1.  What changed.
2.  Files added or modified.
3.  Design decisions and assumptions.
4.  Tests executed and actual results.
5.  Known limitations.
6.  Recommended next step.

**First task:** Perform Phase 0 only. Inspect the existing
AuctionFinderHD project and return an assessment and implementation
plan. Do not modify files until that assessment is presented and
approved.

------------------------------------------------------------------------

## Definition of success

The improvement is successful when the application can take an auction
lot, identify its product with traceable evidence, retrieve candidates
from multiple sources, reject technically incompatible products,
distinguish asking prices from completed sales, and present a defensible
valuation with transparent assumptions.

The goal is not to return the most search results. The goal is to return
the most trustworthy comparisons.
