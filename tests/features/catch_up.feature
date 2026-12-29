Feature: The :05 catch-up re-runs sources whose last run failed (US-0109)

  Background:
    Given a migrated database and an empty archive for retries

  Scenario: A failed source is caught up five minutes later
    Given the NWS forecast failed at the top of the hour
    When the catch-up runs at five past
    Then the NWS forecast ran in the catch-up and succeeded
    And coverage counts a failure and a success in that hour of nws-forecast

  Scenario: The catch-up leaves sources that succeeded alone
    Given the NWS forecast succeeded at the top of the hour
    When the catch-up runs at five past
    Then the catch-up skipped the NWS forecast

  Scenario: A source caught up at five past is due again on the hour
    Given the NWS forecast failed at the top of the hour
    And the catch-up ran at five past
    When the collector runs the NWS forecast an hour after the failure
    Then the NWS forecast ran on the hour and succeeded
