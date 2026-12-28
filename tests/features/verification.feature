Feature: Score temperature forecasts by source and lead time (US-0057, TASK-0057)

  Scenario: MAE and bias per source and lead
    Given recorded vintages from NWS and two Open-Meteo models and the hourly observations they verify against
    When the verify job runs
    Then verification.json has MAE and bias at 24, 48 and 72 h for each source and model, matching hand-computed values

  Scenario: Thin cells are pending, not ranked
    Given a model with 10 matched hours at 72 h
    When the verify job runs
    Then that cell is pending with n 10 and is not ranked

  Scenario: Pruned vintages still score
    Given vintages older than 30 days pruned to verification leads
    When the verify job runs over 90 days
    Then their 24, 48 and 72 h hours are scored
