# AuctionScout Internet Search Enhancement - Phase 1

## Overview
This specification outlines the implementation of Phase 1 improvements to the internet search functionality in AuctionScout. The focus is on adding Amazon integration as a search source, improving error handling, and enhancing query building capabilities.

## Requirements

### Functional Requirements

1. **Amazon Integration**
   - Add Amazon Price Tracking as a new search source
   - Implement product lookup via Amazon Product Advertising API
   - Extract price, title, condition, and URL from Amazon results
   - Handle rate limiting and API errors gracefully

2. **Enhanced Error Handling**
   - Implement cascading fallback strategy when primary sources fail
   - Add graceful degradation when search sources are unavailable
   - Improve error recovery with automatic retries

3. **Query Optimization**
   - Implement synonym expansion for product queries
   - Add product category mapping to refine search terms
   - Dynamic query weighting based on product type and market

4. **Result Ranking**
   - Enhanced ranking algorithm that considers multiple factors
   - Temporal price analysis integration
   - Seller reputation scoring (basic implementation)

### Non-functional Requirements

1. **Performance**
   - Maintain response times under 30 seconds for searches
   - Efficient resource usage with proper timeout handling
   - Asynchronous processing to prevent blocking

2. **Reliability**
   - Graceful degradation when individual sources fail
   - Comprehensive logging for debugging search failures
   - Proper error reporting to users

3. **Maintainability**
   - Modular design that allows easy addition of new sources
   - Clear separation of concerns in code structure
   - Well-documented APIs and interfaces

## Implementation Details

### 1. Amazon Search Source Implementation

#### Class: `AmazonPriceSource`
- Inherits from `PriceSource` protocol
- Implements `search()` method with query parameter
- Uses Amazon Product Advertising API for product lookups
- Returns `ComparableRecord` objects with proper fields

#### Key Features:
- Product title extraction from Amazon listings
- Price normalization to CAD currency
- Condition information (new, used, refurbished)
- URL linking back to original Amazon listing
- Proper similarity scoring based on product match quality

### 2. Enhanced Error Handling

#### Fallback Strategy:
1. Primary source fails → Try secondary sources in priority order
2. All sources fail → Return cached results if available
3. No cached results → Return empty set with error message

#### Rate Limiting:
- Implement exponential backoff for API calls
- Add circuit breaker pattern for failing APIs
- Handle HTTP 429 (rate limited) responses gracefully

### 3. Query Optimization

#### Synonym Expansion:
- Maintain synonym database for common product terms
- Apply expansions to queries before sending to search sources
- Weight synonyms based on relevance to product category

#### Category Mapping:
- Map product titles to categories using keyword matching
- Adjust query weights based on product type (electronics vs. furniture)
- Apply different filtering criteria for different categories

### 4. Improved Ranking Algorithm

#### Enhanced Scoring Factors:
1. **Content Relevance** - Similarity score from search results
2. **Temporal Factor** - Price changes over time (basic implementation)
3. **Source Reliability** - Weight based on source history and accuracy
4. **Seller Reputation** - Basic reputation scoring (to be expanded)

## Data Models

### ComparableRecord Enhancement
Add new fields to support Amazon integration:
```python
class ComparableRecord(BaseModel):
    # Existing fields...
    source: str  # 'amazon', 'ebay_browse', etc.
    condition: str | None  # 'New', 'Used', 'Refurbished'
    listing_type: str  # 'retail', 'visual_match', 'active_ask'
    # New fields for Amazon
    brand: str | None
    asin: str | None  # Amazon Standard Identification Number
```

## API Changes

### Research Pipeline Updates
The `ResearchPipeline` class will be enhanced to:
1. Add Amazon search source to the list of sources
2. Implement improved error handling in the search loop
3. Update result aggregation logic to handle new data fields

### Configuration
Add new environment variables for Amazon integration:
```
AMAZON_ACCESS_KEY_ID=
AMAZON_SECRET_ACCESS_KEY= 
AMAZON_ASSOCIATE_TAG=
AMAZON_REGION=us
```

## Testing Strategy

### Unit Tests
- Test Amazon search source with various product queries
- Validate error handling scenarios
- Test query expansion and synonym functionality
- Verify ranking algorithm outputs

### Integration Tests
- Full end-to-end search test with multiple sources
- Test cascading fallback behavior
- Validate data consistency across different sources

## Implementation Steps

1. **Setup**
   - Create Amazon search source class
   - Add required configuration parameters
   - Set up API credentials handling

2. **Core Implementation**
   - Implement search method for Amazon source
   - Integrate with existing research pipeline
   - Add error handling and fallbacks

3. **Enhancements**
   - Implement query expansion logic
   - Enhance ranking algorithm
   - Add logging and monitoring

4. **Testing & Validation**
   - Run unit tests
   - Execute integration tests
   - Validate against sample data

## Success Metrics

- Search accuracy improved by 20% 
- Average search time reduced by 15%
- Error rate for failed searches reduced by 50%
- Number of successful comparable results increased by 30%

## Risks & Mitigation

### Risk: API Rate Limiting
**Mitigation**: Implement exponential backoff and circuit breaker patterns

### Risk: Amazon API Changes  
**Mitigation**: Design modular architecture that can adapt to API changes

### Risk: Performance Impact
**Mitigation**: Asynchronous processing and proper timeout handling

## Dependencies

- Amazon Product Advertising API access
- Updated Python dependencies (boto3 for AWS integration)
- Proper environment configuration