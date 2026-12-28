Feature: Good day for mowing, painting and kayaking (US-0084)
  The planner finds the next windows where every rule of an activity holds for
  consecutive forecast hours, and publishes them in planner.json.

  Scenario: Mowing waits out 24 hours after rain
    Given rain observed at 06:00 this morning and a dry forecast
    When the read models are published
    Then the first mowing window starts no sooner than 24 hours after the rain
    And today's mowing hours are held back by wet ground

  Scenario: Painting refuses a humid afternoon
    Given a mild forecast with 90% humidity from noon until 17:00
    When the read models are published
    Then painting runs from 08:00 until noon, ended by humidity, and again from 17:00 to dusk

  Scenario: Kayaking needs a rising tide in daylight with no small craft advisory
    Given light wind, a low tide at 09:00 and a high at 15:00, and a small craft advisory tomorrow
    When the read models are published
    Then the only kayaking window is 09:00 to 15:00 today, ended by the falling tide

  Scenario: Every window keeps every rule
    Given hourly forecasts, tides, daylight and marine advisories
    When the planner finds windows for each activity
    Then every hour inside every window satisfies every rule of its activity
    And no window is shorter than its activity's minimum
