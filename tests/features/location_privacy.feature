Feature: Home location privacy (US-0008)

  Scenario: Public endpoints never return precise coordinates
    Given HOME_LAT/HOME_LON set to a precise test location
    When an anonymous client calls GET /api/v1/location
    Then latitude and longitude are rounded to at most 2 decimals and the label is the town name

  Scenario: Precise coordinates never reach tracked files
    Given a tracked file containing the configured precise coordinates
    When running check_location_leak.py
    Then it exits non-zero and names the file

  Scenario: A clean repository passes the leak check
    Given a repository whose tracked files only hold town-level coordinates
    When running check_location_leak.py
    Then it exits zero
