Feature: Greenbank tides and Port Townsend surge (US-0014, TASK-0014)

  Scenario: Tide extremes are served for today
    Given the recorded `9447883` prediction fixture
    When the tide sources are collected and the owner calls `GET /api/v1/tides?days=1`
    Then the response lists alternating high and low events with heights in metres relative to MLLW

  Scenario: Surge is computed from observed minus predicted
    Given an observed water level 0.4 m above prediction at Port Townsend
    When the tides endpoint is called
    Then `surge_m` is 0.4 for that time

  Scenario: Re-fetching predictions is idempotent
    Given the tide predictions were collected
    When the same predictions are collected again the next day
    Then no extreme is duplicated and the run reports 0 inserted

  Scenario: tides.json is published with the other read models
    Given the recorded CO-OPS fixtures
    When a collector run writes rows
    Then tides.json carries the next 7 days of extremes and the latest surge

  Scenario: King tide is flagged
    Given the recorded year of Greenbank high/low predictions
    When a collector run writes rows
    Then tides.json has the 98th-percentile king threshold and marks the highs at or above it
