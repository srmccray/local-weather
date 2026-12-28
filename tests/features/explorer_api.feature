Feature: Query any stored series and the run coverage (US-0075, TASK-0075)

  Scenario: Series are bucketed for the screen
    Given 30 days of 6-minute C1035 observations in the store
    When the owner requests temperature for C1035 over those days in 300 buckets
    Then the response has 300 buckets, each with min, max, mean, first, last and n
    And the bucket minimum and maximum equal the true extremes of the rows they cover

  Scenario: A short range returns raw points
    Given 40 hourly KPAE observations
    When the owner requests them in 300 buckets
    Then the response holds the 40 points themselves

  Scenario: Coverage marks failed and missed runs
    Given a fixture ledger where nws-observations failed for 3 runs and open-meteo skipped one slot
    When the owner requests coverage for that day
    Then nws-observations has 3 hours with failed counts and open-meteo has 1 missed hour

  Scenario: Daily history covers the whole record and the pickers list it
    Given ERA5 daily history for 1950 and 40 hourly KPAE observations
    When the owner lists the stations and requests daily highs for 1950
    Then the stations include KPAE with temperature and era5 with daily highs
    And the 1950 series holds 365 points

  Scenario: Out-of-range and unsigned requests are refused
    Given 40 hourly KPAE observations
    When requests exceed the limits or carry no session
    Then over-limit requests answer 422 with the limit and unsigned ones answer 401

  Scenario: The wind rose counts calms apart
    Given observations with 10 calm hours and 30 hours from the south-southwest
    When the owner requests the wind rose for that range
    Then the SSW sector holds 30 hours and the rose reports 10 calm hours separately
