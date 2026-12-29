Feature: Transient provider errors are retried within the run (US-0107)

  Background:
    Given a migrated database and an empty archive for retries

  Scenario: A transient 502 is retried within the run
    Given the NWS gridpoint answers 502 once and then 200
    When the collector runs the NWS forecast
    Then the nws-forecast run succeeded
    And the gridpoint was requested 2 times

  Scenario: A client error fails at once
    Given the NWS gridpoint answers 404
    When the collector runs the NWS forecast
    Then the nws-forecast run failed
    And the gridpoint was requested 1 times

  Scenario: Retry-After is honoured
    Given the NWS gridpoint answers 503 with Retry-After 3 once and then 200
    When the collector runs the NWS forecast
    Then the nws-forecast run succeeded
    And the run waited 3 seconds

  Scenario: Retries stop at the run budget
    Given the NWS gridpoint answers 502 once and then 200
    And the run budget is spent
    When the collector runs the NWS forecast
    Then the nws-forecast run failed
    And the gridpoint was requested 1 times

  Scenario: A failed fetch leaves the published read models alone
    Given the collector has published once
    And every NWS request answers 502
    When the collector runs again an hour later
    Then no read model was written by that run
