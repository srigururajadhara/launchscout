# Spec Delta

## Purpose

Lets a user run research from a browser form, follow progress, read each stage's findings and download the report.

## ADDED Requirements

### Requirement: Live progress
The UI SHALL show which agent is currently working and, as each agent finishes, what it found.

#### Scenario: Stage completes
- **WHEN** market research finishes
- **THEN** its findings appear and the review analyst is shown as working, before the run ends

### Requirement: Report download
The UI SHALL display the finished report and offer it as a `report.md` download.

#### Scenario: Download
- **WHEN** the user clicks download after a successful run
- **THEN** the browser saves `report.md` and the results stay on screen without re-running

### Requirement: Clear failures
The UI SHALL explain failures in plain language without exposing API keys.

#### Scenario: Missing configuration
- **WHEN** the model name or a required API key is not set
- **THEN** the UI names the missing setting and does not start research

#### Scenario: Failure mid-run
- **WHEN** a provider or search request fails partway through
- **THEN** the UI shows which stage failed and keeps the earlier findings visible

### Requirement: Project setup
The project SHALL run on Python 3.12, read the model and keys from a `.env` file, keep that file out of version control, and document setup in a README with run steps, a real screenshot of the app, a sample input and a sample output.

#### Scenario: Fresh setup
- **WHEN** a user follows the README on Python 3.12 with their own keys
- **THEN** the app starts and completes a run for the sample input

#### Scenario: Screenshot
- **WHEN** a reader opens the README
- **THEN** it shows a screenshot taken from a real run of the app, with no API keys visible

#### Scenario: How the report is saved
- **WHEN** a reader looks up how `report.md` is written
- **THEN** the README explains that the task's `output_file` is used instead of `FileWriterTool`, so only verified text is saved
