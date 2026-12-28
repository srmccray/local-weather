Feature: The two-hour rain nowcast (US-0087)
  Open-Meteo's native 15-minute CONUS models say when rain starts and eases at
  the town point, and the nowcast says so honestly when that is unclear.

  Scenario: Rain starting soon at the town point
    Given a recorded-shape 15-minute forecast where rain reaches the town point at 15:15
    When the nowcast is computed at 15:00
    Then it says light rain starts at 15:15, within 10 minutes
    And on a dry forecast it says there is no rain in the next 2 hours
    And with scattered cells it says showers are possible without a start time

  Scenario: A dry nowcast defers to a flood watch
    Given the recorded dry 15-minute forecast
    When the nowcast is computed with a Flood Watch active for Island County
    Then it is dry and names the Flood Watch instead of promising no rain

  Scenario: The request stays at the town point
    Given the recorded dry 15-minute forecast
    When the nowcast is computed at 15:00
    Then the only request asked both 15-minute models for 8 slots at the town point
