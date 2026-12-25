Feature: The 7-day outlook with the NWS narrative (US-0019, TASK-0019)

  Scenario: The NWS narrative is collected and published
    Given the recorded 12-hour forecast with 14 periods
    When a collector run writes rows
    Then daily.json pairs each day with its day and night narrative and an icon

  Scenario: A failed narrative fetch keeps the forecast and the last narrative
    Given the recorded 12-hour forecast with 14 periods
    When a collector run writes rows
    And a later run cannot fetch the 12-hour forecast
    Then that run is partial and daily.json still has the narrative
