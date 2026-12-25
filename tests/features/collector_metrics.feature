Feature: Collector run metrics for alarms (US-0044, TASK-0044)

  Scenario: A healthy run reports success and a fresh newest observation
    Given the Lambda handler loaded with a migrated database
    When the scheduler invokes the collect job and its log line is captured
    Then the EMF line reports CollectorRunOk 1, rows written, and an observation age

  Scenario: A run with every station failing reports CollectorRunOk 0
    Given a migrated database and an empty archive
    When the collector runs at 05:00 UTC while every station times out
    Then its metrics report CollectorRunOk 0 and no observation age
