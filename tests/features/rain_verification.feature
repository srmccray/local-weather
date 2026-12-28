Feature: Score rain forecasts with a Brier score (US-0058, TASK-0058)

  Scenario: Brier score per source and lead
    Given recorded PoP vintages and the hourly precipitation they verify against
    When the verify job runs
    Then verification.json has Brier score and skill at 24, 48 and 72 h, matching hand-computed values

  Scenario: A dry spell is pending, not perfect
    Given 40 matched hours with no rain
    When the verify job runs
    Then the rain cells are pending because fewer than 3 hours were wet
