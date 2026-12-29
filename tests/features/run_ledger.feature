Feature: Failed runs are classified and recovered runs are marked (US-0108)

  Background:
    Given a migrated database and an empty archive for retries

  Scenario: A run that succeeded on retry shows as recovered
    Given the NWS gridpoint answers 502 once and then 200
    When the collector runs the NWS forecast
    Then the newest nws-forecast ledger row succeeded with 2 attempts and status 200
    And the coverage grid counts that hour of nws-forecast as recovered

  Scenario: A client error is classified with its status
    Given the NWS gridpoint answers 404
    When the collector runs the NWS forecast
    Then the newest nws-forecast ledger row failed as client with status 404 and 1 attempt

  Scenario: A transient error that never cleared is classified
    Given every NWS request answers 502
    When the collector runs the NWS forecast
    Then the newest nws-forecast ledger row failed as transient with status 502 and 3 attempts

  Scenario: No stored error holds a URL
    Given every NWS request answers 502
    When the collector runs every NWS source
    Then no ledger error contains a URL or a query
