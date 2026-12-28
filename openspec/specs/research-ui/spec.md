# research-ui Specification

## Purpose

Lets a user run research from a browser form, follow progress, read each stage's findings and download the report.

## Requirements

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
The README screenshot and `examples/sample_report.md` SHALL come from the same real run, in which at least one price was charted and one labelled not comparable. The README SHALL say what the extra price search did in that run, whether or not it recovered a price. The screenshot SHALL show the form, tracker, trust panel and price chart, with no API keys visible.

#### Scenario: Reader opens the README
- **WHEN** a reader compares the screenshot and the sample report
- **THEN** they show the same competitors and prices, and no key appears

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
