# price-comparison Specification

## Purpose

Shows which verified prices can be compared with each other and keeps proposals apart from market prices.

## Requirements

### Requirement: Price type
Each verified price SHALL have one type: per meal, per dish, for two, subscription or other. The type SHALL be determined from the retrieved source text next to the amount, never from the model's wording, and SHALL be "other" when the source gives no clear or a conflicting indication.

#### Scenario: Stated per meal
- **WHEN** the source says "₹180 per meal"
- **THEN** the price is typed per meal

#### Scenario: Model wording differs
- **WHEN** the report says "per meal" but the source says only "₹200 for two"
- **THEN** the price is typed for two

#### Scenario: No indication
- **WHEN** nothing near the amount in the source says what it buys
- **THEN** the price is typed other

### Requirement: Comparable prices only in the chart
The UI SHALL chart only verified per-meal and subscription prices, keeping apart different types, currencies and subscription periods. All other verified prices SHALL be listed and labelled "not comparable".

#### Scenario: Mixed types
- **WHEN** a run has a per-meal price, a monthly subscription and a single-dish price
- **THEN** the per-meal price and the subscription appear in separate charts and the dish price is listed as not comparable

#### Scenario: Nothing comparable
- **WHEN** no verified price is per meal or subscription
- **THEN** the UI says there is nothing comparable to chart

### Requirement: Proposed prices are separate
Proposed prices SHALL be shown apart from market prices, labelled "Proposed", and SHALL NOT appear in the chart or the verified counts.

#### Scenario: Proposal
- **WHEN** the report proposes ₹180 per box
- **THEN** it is shown as "Proposed" and is not charted
