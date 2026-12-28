Feature: History gaps are visible and alarm (US-0051, TASK-0051)

  Scenario: Recent days inside the ERA5 lag are pending, not overdue
    Given ERA5 through 5 days ago and observations only today
    When the history read model is published
    Then coverage lists the gap days as missing and none as overdue

  Scenario: A stalled top-up becomes overdue and alarms
    Given ERA5 through 12 days ago and no observations for those days
    When a collector run finishes
    Then coverage lists 5 overdue days and the EMF line reports HistoryOverdueDays 5
