Feature: Hourly collector and data freshness (US-0011, TASK-0011)

  Scenario: A collection stores every station's window and archives the raw payloads
    Given a migrated database and an empty archive
    When the collector runs at 05:00 UTC
    Then all four stations' observations are stored and one nws archive batch exists

  Scenario: A run inside the cadence is skipped and a later run is idempotent
    Given a migrated database and an empty archive
    When the collector runs at 05:00 UTC, again at 05:20 and again at 06:10
    Then the second run is skipped and the third inserts nothing new

  Scenario: One failing station does not stop the run
    Given a migrated database and an empty archive
    When the collector runs at 05:00 UTC while station KNUW times out
    Then the run is partial, names KNUW, and the other stations are stored

  Scenario: Every station failing is ledgered and freshness shows no data
    Given a migrated database and an empty archive
    When the collector runs at 05:00 UTC while every station times out
    Then the run is failed and freshness reports never

  Scenario: Freshness turns stale three hours after the newest observation
    Given a migrated database and an empty archive
    When the collector runs at 05:00 UTC
    Then freshness is fresh at 06:00 and stale at 08:00
