Feature: Today's summary in now.json (US-0017, TASK-0017)

  Scenario: Today's summary comes from the primary station since local midnight
    Given hourly observations across local midnight with a 3-hour pressure fall of 2.4 hPa
    When the read models are rendered
    Then `now.json` today has the post-midnight high and low, the summed precipitation, and pressure_trend `falling`
