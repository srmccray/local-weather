Feature: Observation time-series store (US-0010)

  Scenario: Re-ingesting the same payload is idempotent
    Given observations already recorded from a fixture
    When the same payload is ingested again
    Then the row count is unchanged and the run ledger records 0 inserted, 0 updated

  Scenario: Corrected values update in place
    Given a recorded observation
    When a payload for the same key arrives with a different QC'd temperature
    Then one row remains with the new value and revision = 2

  Scenario: Recorded observations are served by station
    Given a recorded observation
    When an anonymous client calls GET /api/v1/observations for K0S9
    Then the response lists it in SI units with UTC timestamps
