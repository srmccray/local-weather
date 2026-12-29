Feature: Choose the forecast source from the scores (US-0118, TASK-0118)

  Scenario: Too few scored days keeps NWS
    Given 8 days of scores where ECMWF beats NWS on temperature by 0.4 °C
    When the verify job runs
    Then NWS is used for temperature because fewer than 14 days are scored

  Scenario: A better source takes over, and a slightly better one does not
    Given 16 days of scores where ECMWF beats NWS on temperature by 0.4 °C
    When the verify job runs
    Then ECMWF is selected for temperature with a bias of 0.6 °C
    Given HRRR is added, 0.1 °C better than ECMWF
    When the verify job runs
    Then ECMWF is still selected for temperature
    Given GEM is added, 0.4 °C better than ECMWF
    When the verify job runs
    Then GEM is selected for temperature with a bias of 0 °C

  Scenario: best_match is never chosen
    Given 16 days of scores where Open-Meteo best_match is best on temperature
    When the verify job runs
    Then best_match is not selected for temperature

  Scenario: A stale source is not eligible
    Given 16 days of scores where ECMWF beats NWS on temperature but its newest forecast is 20 hours old
    When the verify job runs
    Then NWS is selected for temperature on its own scores

  Scenario: Rain chance is chosen by Brier score
    Given 16 days of scores where ECMWF wins on temperature and NWS on rain chance
    When the verify job runs
    Then ECMWF is selected for temperature and NWS for rain chance
