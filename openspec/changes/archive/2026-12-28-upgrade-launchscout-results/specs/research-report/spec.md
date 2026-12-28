# Spec Delta

## ADDED Requirements

### Requirement: Run settings in the report
The report SHALL state, before its first section, the depth used and its limits, and whether an extra price search was made and for whom it still found nothing. These lines SHALL be written by the system, not the model.

#### Scenario: Quick run
- **WHEN** a Quick run succeeds
- **THEN** the report states Quick, 3 competitors, 6 searches and 12 steps
