# source-grounding Specification

## Purpose

Keeps every factual price and claim traceable to a web source retrieved during the run, so that nothing invented reaches the user.

## Requirements

### Requirement: Cited facts
Every factual price or claim about a competitor, customer or market SHALL carry at least one source URL. A fact with no source SHALL read "not found".

#### Scenario: Unsourced statement
- **WHEN** a stage's output states a competitor fact with no source URL
- **THEN** the system replaces it with "not found" before later stages or the user see it

### Requirement: Sources come from tools
A source URL SHALL count only if a search returned it or a page at it was successfully read during the same run.

#### Scenario: Invented URL
- **WHEN** output cites a URL that no tool returned in this run
- **THEN** the URL is removed and the statement relying solely on it reads "not found"

#### Scenario: Failed page read
- **WHEN** reading a page fails or returns an error status
- **THEN** that attempt does not make the URL citable

### Requirement: Prices match their source
A sourced price SHALL appear in the text retrieved for at least one of the URLs cited for it.

#### Scenario: Price absent from source
- **WHEN** a price is cited to a URL whose retrieved text does not contain that amount
- **THEN** the price reads "not found"

#### Scenario: Price without a currency
- **WHEN** a price field says "999 per meal" and the cited source says "Rs 150"
- **THEN** the price reads "not found"

### Requirement: Recommendations are labelled
Proposed prices, budgets and actions are the system's own advice. The system SHALL label them as recommendations so they cannot be mistaken for sourced facts.

#### Scenario: Recommended price
- **WHEN** the report suggests what the new business should charge
- **THEN** the amount is marked as a proposal and is not presented as a market price

### Requirement: Backfilled prices name their competitor
A price added by the extra search SHALL pass the same source checks as any price, and the cited source's retrieved text SHALL also name that competitor.

#### Scenario: Another business's price
- **WHEN** the search returns a page with a price that does not mention the competitor
- **THEN** that price is rejected
