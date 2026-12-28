# Spec Delta

## REMOVED Requirements

### Requirement: Summary tiles
**Reason**: Replaced by the trust panel in `evidence-view`, which counts verified and unverified facts as well as prices and sources.
**Migration**: "Prices with sources" and "Distinct sources used" continue as trust panel tiles; "Competitors found" is visible as the number of competitor cards.

## MODIFIED Requirements

### Requirement: Result views
After a successful run the UI SHALL show the trust panel, then the Markdown, PDF and CSV downloads, then tabs: Report, Competitors, Prices, Proof, Agent findings and Sources. Table cells reading "not found" SHALL be visually muted on screen, and the downloaded Markdown SHALL be the verified report unchanged.

#### Scenario: Browsing results
- **WHEN** a run succeeds
- **THEN** each tab shows its content, and Agent findings shows all four agents' findings

#### Scenario: Unknown cell
- **WHEN** a table cell reads "not found"
- **THEN** it is shown muted and the downloaded report still reads "not found"

#### Scenario: Prices
- **WHEN** a finding or report contains amounts written with `$`
- **THEN** they appear as written, not as mathematical notation

### Requirement: Current screenshot
The README screenshot and `examples/sample_report.md` SHALL come from the same real run, in which at least one price was charted and one labelled not comparable. The README SHALL say what the extra price search did in that run, whether or not it recovered a price. The screenshot SHALL show the form, tracker, trust panel and price chart, with no API keys visible.

#### Scenario: Reader opens the README
- **WHEN** a reader compares the screenshot and the sample report
- **THEN** they show the same competitors and prices, and no key appears

## ADDED Requirements

### Requirement: Depth selector
The form SHALL offer Quick, Standard and Deep, with Standard preselected and a short note on what each costs relative to the others.

#### Scenario: Chosen depth
- **WHEN** the user picks Quick and submits
- **THEN** the run uses Quick limits

### Requirement: Competitor cards
The Competitors tab SHALL show one card per competitor with its price and price type, channel, strength, weakness and source links.

#### Scenario: Partly unknown competitor
- **WHEN** a competitor has no verified price
- **THEN** its card says "not found" for price
