# report-export Specification

## Purpose

Lets the user keep a run, export it in several formats and open it again later.

## Requirements

### Requirement: Export formats
The UI SHALL offer the verified report as Markdown and PDF, and the competitor table as CSV.

#### Scenario: Indian text in PDF
- **WHEN** the report contains ₹ and Tamil text
- **THEN** the PDF shows both with correct glyphs and Tamil vowel signs in the right positions

#### Scenario: Spreadsheet safety
- **WHEN** a table cell begins with `=`, `+`, `-` or `@`
- **THEN** the CSV stores it so that a spreadsheet does not run it as a formula

### Requirement: Saved runs
Each successful run SHALL be saved in its own `runs/<timestamp>/` folder holding `report.md`, `report.pdf`, `competitors.csv` and `evidence.json`, without overwriting an earlier run and without any API key. The `runs/` folder SHALL be excluded from version control.

#### Scenario: Two runs
- **WHEN** two runs succeed, even within the same second
- **THEN** two folders exist, each with its four files

#### Scenario: PDF cannot be made
- **WHEN** PDF generation fails
- **THEN** the other files are still saved, results are still shown, and the UI says the PDF is unavailable

### Requirement: Reopen past runs
A sidebar SHALL list saved runs, newest first, and show a chosen run's results without any search or model call.

#### Scenario: Reopen
- **WHEN** the user picks a past run
- **THEN** its report, prices, competitors, proof, findings and downloads are shown

#### Scenario: Damaged run folder
- **WHEN** a saved run is missing or has unreadable files
- **THEN** the UI says it cannot be opened and keeps working
