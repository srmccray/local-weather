Feature: Forecast retention compacts old vintages (US-0034, TASK-0034)

  Scenario: Old vintages are compacted to verification leads
    Given 45 days of hourly NWS vintages with 168 hours each
    When the prune job runs
    Then vintages older than 30 days keep only rows at the 7 verification lead times

  Scenario: Recent vintages are untouched
    Given vintages from the last 30 days
    When the prune job runs
    Then their row count is unchanged

  Scenario: Pruning twice changes nothing
    Given the prune job has run
    When it runs again at the same time
    Then it deletes 0 rows

  Scenario: The owner sees storage use
    Given a signed-in owner
    When GET /api/v1/admin/storage is called
    Then it lists row counts per table and the forecast rows inside and outside the window, and an anonymous call answers 401
