Feature: Dashboard read models as static JSON (US-0031, TASK-0031)

  Scenario: Collection publishes fresh read models
    Given a collector run that records a new K0S9 observation and an NWS vintage
    When the run finishes
    Then now.json has that observation as primary, generated_at is the run time, hourly.json holds 48 forecast hours, and one /data/* invalidation was requested

  Scenario: Read models never carry the home location
    Given precise home coordinates are configured
    When read models are rendered
    Then every document's location is 48.09, -122.58 and no precise coordinate appears in any file

  Scenario: A run that wrote nothing publishes nothing
    Given every source is skipped or unchanged
    When the collector runs
    Then no file is written and no invalidation is requested
