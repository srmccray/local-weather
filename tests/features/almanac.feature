Feature: Sun, moon, daylight and golden hour (US-0022, TASK-0022)

  Scenario: Solstice day length is shortest
    Given the town point
    When the almanac is requested for each day of December
    Then December 21 or 22 has the minimum day length

  Scenario: Sun times match the NOAA calculator
    Given 2026-06-21 and 2026-12-21 at the town point
    When `GET /api/v1/almanac?date=` is called
    Then sunrise and sunset are within 2 minutes of the NOAA Solar Calculator

  Scenario: Moon phases match published times
    Given the published new and full moons of January 2024
    When the next phases are computed from a day before each
    Then each is within 6 hours of the published time

  Scenario: The almanac read model covers today and the next 7 days
    Given the read models are rendered on 2026-12-25
    Then `almanac.json` has 8 days from 2026-12-25 with sun events and a moon phase
