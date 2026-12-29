Feature: Three failures in a row raise one alarm (US-0110)

  Background:
    Given a migrated database and a recording alarm sink

  Scenario: A third failure in a row raises one alarm
    Given nws-marine has failed two runs in a row
    When its third run fails with a 503
    Then one alarm names nws-marine, transient and 503

  Scenario: One or two failures raise nothing
    When nws-marine fails twice
    Then no alarm was sent

  Scenario: A fourth failure raises nothing more
    Given nws-marine has failed three runs in a row
    When its fourth run fails with a 503
    Then only the first alarm was sent

  Scenario: The next success sends one recovery
    Given nws-marine has failed three runs in a row
    When its next run succeeds
    Then the last alarm says nws-marine recovered
    And a later success sends nothing more

  Scenario: A failed send never fails the collection
    Given the alarm sink is down
    And nws-marine has failed two runs in a row
    When its third run fails with a 503
    Then the run still reports nws-marine failed
