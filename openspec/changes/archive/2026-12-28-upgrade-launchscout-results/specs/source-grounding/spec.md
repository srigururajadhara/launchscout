# Spec Delta

## ADDED Requirements

### Requirement: Backfilled prices name their competitor
A price added by the extra search SHALL pass the same source checks as any price, and the cited source's retrieved text SHALL also name that competitor.

#### Scenario: Another business's price
- **WHEN** the search returns a page with a price that does not mention the competitor
- **THEN** that price is rejected
