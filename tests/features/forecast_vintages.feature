Feature: NWS forecast vintages (US-0012, TASK-0012)

  Scenario: A new NWS issuance appends a vintage
    Given a stored NWS vintage from the recorded gridpoint
    When a gridpoint with a later updateTime is collected an hour later
    Then two vintages exist and the hourly forecast serves the later issuance

  Scenario: An unchanged issuance is not duplicated
    Given a stored NWS vintage from the recorded gridpoint
    When the same gridpoint is collected an hour later
    Then still one vintage exists and the forecast source reports 0 inserted

  Scenario: Hourly values come out in SI units for every hour of each interval
    Given a stored NWS vintage from the recorded gridpoint
    When the owner reads the hourly forecast
    Then wind is in m/s, a 6-hour precipitation total is split over its 6 hours, and every valid hour appears once

  Scenario: The daily forecast rolls up local days
    Given a stored NWS vintage from the recorded gridpoint
    When the owner reads the daily forecast
    Then each day's extremes and precipitation total match that America/Los_Angeles day's hours
