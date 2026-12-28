# Spec Delta

## MODIFIED Requirements

### Requirement: Competitor findings
Market research SHALL report real competitors serving the given city, aiming for at least 3 and at most the chosen depth's maximum, each with price, offers and marketing or sales channels. Unavailable details SHALL read "not found".

#### Scenario: Fewer than three verifiable competitors
- **WHEN** only one or two competitors can be verified from sources
- **THEN** the system reports those, states that no more were found, and invents none

#### Scenario: Known competitors supplied
- **WHEN** the user lists known competitors
- **THEN** each is researched and included, or reported as not found, even beyond the depth's maximum

## ADDED Requirements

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
