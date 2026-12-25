Feature: Raw payload archive and replay (US-0032)

  Scenario: Every provider fetch is archived
    Given ARCHIVE_URL pointing at a local directory and the NWS fixture adapter
    When observations for K0S9 are fetched through the archiving wrapper
    Then one gzip object exists under today's raw/nws/ prefix and decompresses to the fetched payload

  Scenario: Replay rebuilds an empty database
    Given an archive of 7 days of payloads and an empty database
    When running scripts/replay.py --since 7d
    Then observation counts equal those of the original database
