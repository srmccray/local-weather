Feature: Poll NWS alerts every 15 minutes without waking the database (US-0033, TASK-0033)

  Scenario: Unchanged alerts cause no database work
    Given alerts.json was published from the current feed
    When the poller runs with a database URL that cannot be reached
    Then it succeeds with "unchanged", and alerts.json and the archive are untouched

  Scenario: An unchanged feed is recognised from alerts.json alone
    Given alerts.json was published from the current feed
    When a cold container polls with a database URL that cannot be reached
    Then it succeeds with "unchanged", and alerts.json and the archive are untouched

  Scenario: A new advisory is published within one poll
    Given a new Coastal Flood Advisory appears in the feed
    When the poller runs
    Then the alert is stored, alerts.json is republished with it, and only /data/alerts.json is invalidated

  Scenario: An expired advisory is removed within one poll
    Given a published advisory has dropped out of the feed
    When the poller runs
    Then alerts.json lists no alerts and the run summary reports it as removed
