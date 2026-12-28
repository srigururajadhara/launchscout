# competitor-research Specification

## Purpose

Turns a business idea, city and target customer into staged competitor research: competitors, customer feedback, strategy and a report.

## Requirements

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
Market research SHALL report real competitors serving the given city, aiming for at least 3 and at most the chosen depth's maximum, each with price, offers and marketing or sales channels. Unavailable details SHALL read "not found".

#### Scenario: Fewer than three verifiable competitors
- **WHEN** only one or two competitors can be verified from sources
- **THEN** the system reports those, states that no more were found, and invents none

#### Scenario: Known competitors supplied
- **WHEN** the user lists known competitors
- **THEN** each is researched and included, or reported as not found, even beyond the depth's maximum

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

### Requirement: Research depth
A run SHALL use Quick, Standard (default) or Deep, limiting respectively to 3, 5 and 8 competitors, 6, 15 and 30 searches per research agent, and 12, 20 and 30 steps per agent.

#### Scenario: Search limit reached
- **WHEN** an agent has used its searches and asks for another
- **THEN** no search is sent and the agent is told to work with what it has

### Requirement: Price backfill
When fewer than 3 competitors have a verified price after market research, the system SHALL make one targeted price search for each competitor lacking one, in a single pass per run, and SHALL report those still without a price. These searches are in addition to the agents' limits.

#### Scenario: Price recovered
- **WHEN** the extra search finds a price that passes verification
- **THEN** that competitor shows it with its source in the report

#### Scenario: Still missing
- **WHEN** the extra search finds no verifiable price
- **THEN** the price reads "not found" and the report says it was searched for again

#### Scenario: Not needed
- **WHEN** three or more competitors already have a verified price
- **THEN** no extra search is made

#### Scenario: Extra search fails
- **WHEN** the extra search or its extraction errors
- **THEN** the run continues with those prices reading "not found"
