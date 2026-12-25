Feature: Home location privacy (US-0008)

  Scenario: Anonymous callers never receive a location
    Given HOME_LAT/HOME_LON set to a precise test location
    When an anonymous client calls GET /api/v1/location
    Then it answers 401 and the body holds no coordinates

  Scenario: Precise coordinates never reach tracked files
    Given a tracked file containing the configured precise coordinates
    When running check_location_leak.py
    Then it exits non-zero and names the file

  Scenario: A clean repository passes the leak check
    Given a repository whose tracked files only hold town-level coordinates
    When running check_location_leak.py
    Then it exits zero
