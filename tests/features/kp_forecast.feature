Feature: The SWPC Kp forecast is collected (US-0122)

  Scenario: The Kp forecast is stored
    Given the recorded SWPC Kp forecast
    When the collector runs and the Kp source is due
    Then each 3-hour period is stored with its Kp and kind
    And the source is not fetched again for 3 hours

  Scenario: A transient 502 from SWPC is retried
    Given SWPC answers 502 once and then the recorded forecast
    When the collector runs and the Kp source is due
    Then the swpc-kp run succeeded after 2 requests

  Scenario: A forecast with no usable period fails the run
    Given SWPC answers with rows that are all malformed
    When the collector runs and the Kp source is due
    Then the swpc-kp run failed and nothing is stored
