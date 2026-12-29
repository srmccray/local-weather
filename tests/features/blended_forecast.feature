Feature: Publish the blended forecast (US-0119, TASK-0119)

  Scenario: The 48 hours draws the chosen temperatures
    Given ECMWF is picked for temperature with a bias of +0.5 °C and HRRR for rain chance
    When the collector publishes the read models
    Then each hour of the 48 hours is ECMWF minus 0.5 °C, or NWS where ECMWF has no value
    And each hour's rain chance is HRRR's, or NWS where HRRR has no value
    And NWS values are kept beside them, in the hours and the days
    And selection says what was picked and how many hours kept NWS

  Scenario: With nothing picked the forecast is NWS's
    Given nothing has been picked yet
    When the collector publishes the read models
    Then every hour and day equals its NWS value
    And selection says NWS is used for both variables because nothing was chosen yet
