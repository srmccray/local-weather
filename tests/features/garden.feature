Feature: The growing season so far
  As Wren, I want growing degree days and chill hours against normal where one exists, so I
  can tell whether the season is running early or late.

  Scenario: Degree days match a hand calculation
    Given a recorded year of daily history and the 1991-2020 normals
    When garden.json is published
    Then growing degree days to date match a hand calculation within 1 degree day
    And the normal to date uses the same modified base-50°F method

  Scenario: Chill hours count ERA5 and then the station
    Given ERA5 hourly temperatures since November 1 and newer C1035 readings
    When garden.json is published
    Then chill hours count every hour at or below 45°F once, and the station hours as estimated

  Scenario: The daily backfill fills the season's hours
    Given no hourly history yet
    When the daily backfill runs for chill hours
    Then every hour since November 1 is stored, and a second run adds none

  Scenario: Soil temperature comes from the Open-Meteo forecast
    Given the recorded Open-Meteo forecast with 6 cm soil temperature
    When the Open-Meteo collector runs and publishes
    Then garden.json gives the current soil temperature and a mean for each full local day
