Feature: The nowcast refreshes every 15 minutes (US-0088)
  The nowcast job fetches Open-Meteo's 15-minute forecast at the town point,
  archives it, and publishes nowcast.json alone, without the database.

  Scenario: The nowcast refreshes every 15 minutes
    Given a recorded Open-Meteo 15-minute response and a published alerts.json
    When the nowcast job runs
    Then nowcast.json is published alone, with the raw payload archived
    And no database connection is opened

  Scenario: A failed fetch publishes nothing
    Given Open-Meteo answering 503
    When the nowcast job runs
    Then it reports failed and nowcast.json is not published

  Scenario: A dry nowcast names an active flood watch
    Given a recorded Open-Meteo 15-minute response and a Flood Watch in alerts.json
    When the nowcast job runs
    Then nowcast.json is dry and names the Flood Watch

  Scenario: The scheduled event reaches the job
    Given the job runner with fixture providers
    When the scheduler sends the nowcast event
    Then the runner answers as the nowcast job
