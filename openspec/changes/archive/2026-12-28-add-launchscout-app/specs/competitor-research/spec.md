# Spec Delta

## Purpose

Turns a business idea, city and target customer into staged competitor research: competitors, customer feedback, strategy and a report.

## ADDED Requirements

### Requirement: Distinct agents
Each of the four agents (Market Researcher, Review Analyst, Strategy Analyst, Report Writer) SHALL have its own role, goal and backstory, none shared with another agent.

#### Scenario: Agent definitions
- **WHEN** the four agents are set up for a run
- **THEN** each has a non-empty role, goal and backstory that differ from those of the other three

### Requirement: Research inputs
The system SHALL accept a business idea, a city and a target customer as required inputs, and a list of known competitors as an optional input. It SHALL work for any idea and city without code changes.

#### Scenario: Missing required input
- **WHEN** the user starts research with the idea, city or target customer blank
- **THEN** the system names the missing fields and does not start research

#### Scenario: Different idea and city
- **WHEN** the user submits a second run with a different idea and city
- **THEN** the research and report concern the new idea and city only

### Requirement: Staged sequential research
The system SHALL run market research, review analysis, strategy analysis and report writing one after another, each stage receiving the earlier stages' output. Only the first two stages SHALL search or read the web.

#### Scenario: Later stage builds on earlier findings
- **WHEN** review analysis starts
- **THEN** it covers the competitors identified by market research

### Requirement: Competitor findings
Market research SHALL report 3 to 5 real competitors serving the given city, each with price, offers and marketing or sales channels. Unavailable details SHALL read "not found".

#### Scenario: Fewer than three verifiable competitors
- **WHEN** only one or two competitors can be verified from sources
- **THEN** the system reports those, states that no more were found, and invents none

#### Scenario: Known competitors supplied
- **WHEN** the user lists known competitors
- **THEN** each is researched and included, or reported as not found

### Requirement: Customer feedback findings
Review analysis SHALL report, for each competitor, what customers like and what they complain about.

#### Scenario: No reviews available
- **WHEN** no review source is found for a competitor
- **THEN** its likes and complaints read "not found"

### Requirement: Strategy findings
Strategy analysis SHALL produce a competitor comparison matrix, a market gap, and a recommended price and positioning, using only earlier findings.

#### Scenario: Matrix covers researched competitors
- **WHEN** strategy analysis completes
- **THEN** the matrix has one row per competitor from market research
