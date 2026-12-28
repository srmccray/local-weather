Feature: Today against normals and records (US-0026)

  Scenario: Records come from the Coupeville period of record
    Given forty years of Coupeville days for December 24
    When the owner calls `GET /api/v1/climate/today` for 2026-12-24
    Then the record high and low and their years match those days, labelled with the station and period of record

  Scenario: Departure from normal and a broken record
    Given a normal high of 46 degF, a record high of 55 degF in 1934 and an observed high of 57
    When the owner calls `GET /api/v1/climate/today` for 2026-12-24
    Then the high departs by the 11 degF difference and the record is reported broken

  Scenario: climate.json is published with this month
    Given forty years of Coupeville days for December 24
    When a collector run publishes the read models
    Then `climate.json` has today's normal and records and every day of this month so far

  Scenario: Today still compares so far
    Given forty years of Coupeville days for December 24
    When a collector run publishes the read models
    Then `climate.json` observed carries today's 5-hour rollup and the departures come from it
