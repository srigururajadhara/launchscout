# research-report Specification

## Purpose

Delivers the research as a consistently structured Markdown report that the user can keep and share.

## Requirements

### Requirement: Report sections
The report SHALL contain, in order: Key Competitors, Customer Complaints, Market Gap, Recommended Positioning, 30-Day Launch Plan, Sources.

#### Scenario: Complete report
- **WHEN** a run succeeds
- **THEN** all six sections are present in that order

### Requirement: Key Competitors table
Key Competitors SHALL be a table with the columns Competitor, Price, Channel, Strength, Weakness, in that order, and one row per researched competitor. Each fact cell SHALL carry a source link or read "not found".

#### Scenario: Complete table
- **WHEN** a run succeeds
- **THEN** Key Competitors holds the five-column table with a row for every competitor from market research

#### Scenario: Missing detail
- **WHEN** no source supports a competitor's strength
- **THEN** its Strength cell reads "not found"

### Requirement: Sources section
The Sources section SHALL list each verified URL cited elsewhere in the report exactly once, and no other URL.

#### Scenario: Consistent sources
- **WHEN** the report is produced
- **THEN** every cited URL is listed in Sources and every listed URL is cited

### Requirement: Saved report
The system SHALL save the verified report as `report.md`, replacing any report from an earlier run.

#### Scenario: Saved copy matches display
- **WHEN** a run succeeds
- **THEN** `report.md` holds the same content the user sees and downloads

### Requirement: Run settings in the report
The report SHALL state, before its first section, the depth used and its limits, and whether an extra price search was made and for whom it still found nothing. These lines SHALL be written by the system, not the model.

#### Scenario: Quick run
- **WHEN** a Quick run succeeds
- **THEN** the report states Quick, 3 competitors, 6 searches and 12 steps
