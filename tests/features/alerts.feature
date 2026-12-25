Feature: NWS alerts with history (US-0013, TASK-0013)

  Scenario: Active alerts are served in significance order
    Given the recorded feed with a Coastal Flood Watch, a Coastal Flood Advisory and a Special Weather Statement
    When the alerts source is collected and the owner lists active alerts
    Then the watch is listed first and the advisory comes before the statement, each with its headline, onset and ends times

  Scenario: Superseded alerts leave the active list
    Given an advisory that a later update references
    When the update is collected
    Then only the update is active, and the original is still in the history

  Scenario: An alert that drops out of the feed is no longer active
    Given an advisory was collected
    When the next fetch no longer contains it
    Then the active list is empty, the history still has it, and alerts.json lists no alerts

  Scenario: alerts.json is published with the other read models
    Given the recorded alert feed
    When a collector run writes rows
    Then alerts.json carries the active set in order and its digest, with the town point as its location
