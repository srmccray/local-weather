Feature: Score rain forecasts with a Brier score (US-0058, TASK-0058)

  Scenario: Brier score per source and lead
    Given recorded PoP vintages and the hourly precipitation they verify against
    When the verify job runs
    Then verification.json has Brier score and skill at 24, 48 and 72 h, matching hand-computed values

  Scenario: A dry spell is pending, not perfect
    Given 40 matched hours with no rain
    When the verify job runs
    Then the rain cells are pending because fewer than 3 hours were wet

  Scenario: A dry routine hour counts (US-0117)
    Given 30 hours of routine KPAE METARs with no precipitation group, each followed by a five-minute report
    And NWS forecasts of 30 % for those hours, issued 24 h before
    When the verify job runs
    Then every hour is scored as dry and none is skipped

  Scenario: The routine report's rain wins in its hour (US-0117)
    Given 30 hours where a SPECI reports 0.5 mm, the routine METAR 1.3 mm and a five-minute report none
    And NWS forecasts of 30 % for those hours, issued 24 h before
    When the verify job runs
    Then every hour is scored as wet

  Scenario: A station without a gauge is still skipped (US-0117)
    Given 30 hours of K0S9 reports with no precipitation value
    And NWS forecasts of 30 % for those hours, issued 24 h before
    When the verify job runs
    Then no hour is scored and every hour is counted as skipped
