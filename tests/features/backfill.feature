Feature: Backfill long daily history (US-0016, TASK-0016)

  Scenario: Backfill is resumable and idempotent
    Given a backfill interrupted after 1990
    When the command is rerun
    Then it resumes at 1991 and the final row counts equal an uninterrupted run

  Scenario: Sources are labelled by kind
    Given a completed backfill
    When the owner queries daily history for 2020-01-01
    Then ERA5 rows are marked `modelled`, ACIS and CoCoRaHS rows `observed`, and the Coupeville normal for January 1 is included

  Scenario: ACIS flags become values, not errors
    Given an ACIS day with precipitation `T` and another with `M`
    When it is backfilled
    Then the trace day stores 0 mm flagged `trace` and the missing day stores no precipitation

  Scenario: A rate limit pauses the backfill instead of failing it
    Given ERA5 answers 429 for the hourly data of 1942
    When the backfill runs and is rerun after the limit clears
    Then the first run is partial with its progress kept through 1941, and the rerun completes the range

  Scenario: Hourly ERA5 stays out of the database
    Given a completed ERA5 backfill
    When the archive is listed
    Then there is one `raw/era5-hourly/<year>.json.gz` per year and no hourly ERA5 rows in the database
