# evidence-view Specification

## Purpose

Lets a reader check what supports each fact and see how much of the report could not be verified.

## Requirements

### Requirement: Proof drawer
For each cited fact in the report the UI SHALL offer the fact, a passage of the text retrieved from each cited source during the run, and a link to that source. Passages SHALL be shown as plain text, never as HTML or Markdown.

#### Scenario: Cited price
- **WHEN** the user opens the proof for a price
- **THEN** they see a passage containing that amount and a link to the source

#### Scenario: No matching passage
- **WHEN** no part of the retrieved text shares the fact's amount or wording
- **THEN** the UI says no matching passage was found and still links the source

#### Scenario: Markup in retrieved text
- **WHEN** a passage contains `<script>` or `<img onerror=...>`
- **THEN** it is displayed as literal text

### Requirement: Trust panel
The UI SHALL show tiles for verified facts against "not found" facts, competitors with a verified price, and distinct sources used, followed by a plain list naming each thing that could not be verified. A fact is a competitor table cell other than the name, a customer complaint or a market gap evidence item; recommendations and proposals are not facts.

#### Scenario: Partly verified report
- **WHEN** a competitor's Weakness reads "not found"
- **THEN** it counts as not found and the list names that competitor and Weakness

#### Scenario: Everything verified
- **WHEN** no fact reads "not found"
- **THEN** the UI says everything listed in the report was verified against a source
