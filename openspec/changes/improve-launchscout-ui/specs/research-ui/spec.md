# Spec Delta

## Purpose

Lets a user run research from a browser form, follow progress, read each stage's findings and download the report.

## ADDED Requirements

### Requirement: Visual design
The UI SHALL use a light theme with a warm off-white background, white cards, a deep teal primary color, serif headings, rounded corners and a faint paper-grain background. Text, including muted text, SHALL have a contrast ratio of at least 4.5:1 against its background.

#### Scenario: Readable text
- **WHEN** any screen of the app is shown
- **THEN** body, heading, button and muted text meet the 4.5:1 contrast ratio

### Requirement: Start screen
The UI SHALL show a title, a one-line subtitle and a form inside a card holding business idea, city, target customer and known competitors, with idea and city side by side when the window is wide enough.

#### Scenario: First visit
- **WHEN** the user opens the app
- **THEN** they see the title, subtitle, form card and example button, and no progress or results

### Requirement: Example input
The UI SHALL offer a "Try the millet example" button that fills the form without starting research.

#### Scenario: Example chosen
- **WHEN** the user clicks "Try the millet example"
- **THEN** idea is "Healthy millet meal boxes delivered for lunch", city is "Coimbatore", target customer is "Office workers, age 25 to 40", known competitors is empty, and no research runs

### Requirement: Progress tracker
The UI SHALL show the four agents in order, each marked waiting, working or done, updated as each agent finishes, and SHALL make each finished agent's findings available under that agent's name.

#### Scenario: Partway through
- **WHEN** market research has finished and the run continues
- **THEN** Market Researcher is done with its findings available, Review Analyst is working, and the other two are waiting

#### Scenario: Successful run
- **WHEN** all four agents finish
- **THEN** all four are done and each agent's findings are available in the Agent findings tab

#### Scenario: Failed run
- **WHEN** a run fails at the second agent
- **THEN** the second agent is marked failed, later agents stay waiting, and the first agent's findings stay available

### Requirement: Summary tiles
After a successful run the UI SHALL show three counts taken from the verified report: competitors found (Key Competitors rows with at least one source link), prices with sources (Price cells with a source link) and distinct sources used (entries in the Sources section).

#### Scenario: Mixed table
- **WHEN** the report has three competitor rows with a source link, two of them with a sourced price, one further row reading only "not found", and four listed sources
- **THEN** the tiles read 3, 2 and 4

#### Scenario: Nothing verified
- **WHEN** the report has no competitor rows and no sources
- **THEN** all three tiles read 0

### Requirement: Result views
After a successful run the UI SHALL offer the `report.md` download above three tabs: Report, Agent findings and Sources. Table cells reading "not found" SHALL be visually muted on screen, and the downloaded file SHALL be the verified report unchanged.

#### Scenario: Browsing results
- **WHEN** a run succeeds
- **THEN** Report shows the report, Agent findings shows all four agents' findings, and Sources lists the report's sources

#### Scenario: Unknown cell
- **WHEN** a table cell reads "not found"
- **THEN** it is shown muted and the downloaded report still reads "not found"

#### Scenario: Prices
- **WHEN** a finding or report contains amounts written with `$`
- **THEN** they appear as written, not as mathematical notation

### Requirement: Safe rendering
The UI SHALL NOT render model, search, scraped or user-entered text as raw HTML.

#### Scenario: Injected markup
- **WHEN** a report or finding contains `<script>` or `<img onerror=...>`
- **THEN** that text is not passed to the page as raw HTML, so nothing in it runs

### Requirement: Narrow windows
The UI SHALL remain usable at narrow laptop and phone widths, without the page itself scrolling sideways.

#### Scenario: Phone width
- **WHEN** the app is viewed 390 pixels wide
- **THEN** form fields, tracker steps and tiles stack, long links wrap, and wide tables scroll within their own area

### Requirement: Current screenshot
The README screenshot SHALL come from a real run and show the form filled with the millet example, the tracker, the summary tiles and the start of the report table, with no API keys visible.

#### Scenario: Reader opens the README
- **WHEN** a reader views the screenshot
- **THEN** all four parts are visible and no key appears
