Feature: Every API route except sign-in and health needs the owner (US-0039)

  Scenario: Anonymous API calls are refused without touching the database
    Given no session cookies and an app whose database cannot be reached
    When the observations, location and freshness routes are called
    Then each answers 401 Problem Details

  Scenario: A signed-in non-owner is refused
    Given a valid access token for an account that is not in OWNER_EMAILS
    When the observations route is called
    Then it answers 403 Problem Details

  Scenario: Signed-in owner reads the exact location
    Given a signed-in owner and precise home coordinates configured
    When the location route is called
    Then it returns the configured coordinates with precision exact

  Scenario: Health stays public
    Given no session cookies and a working database
    When GET /healthz and GET /healthz?check_db=true are called
    Then both answer 200
