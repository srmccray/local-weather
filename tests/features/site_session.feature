Feature: Edge-verifiable site-session cookie and silent resume (US-0038)

  Scenario: Sign-in sets the site cookie
    Given the identity sandbox with an owner
    When the owner completes login and callback
    Then the response sets lw_site for the edge, valid with the active key for at most 12 hours

  Scenario: Refresh re-mints the site cookie
    Given a signed-in owner whose site cookie was minted an hour ago
    When the SPA refreshes with a valid CSRF header
    Then a new lw_site with a later exp is set alongside a new access token

  Scenario: Sign-out clears the site cookie
    Given a signed-in owner
    When the owner signs out
    Then lw_site, the access, both refresh paths and the CSRF cookies are cleared

  Scenario: Resume re-mints a lapsed site cookie without a Google round trip
    Given a signed-in owner whose site cookie has expired
    When the browser follows the edge redirect to resume with return_to /history
    Then a fresh lw_site and access cookie are set and it redirects to /history using the refresh grant

  Scenario: Resume without a refresh token starts sign-in
    Given a browser with no cookies
    When the browser follows the edge redirect to resume with return_to /history
    Then it is redirected to /api/v1/auth/login?return_to=%2Fhistory

  Scenario: Resume with a refused refresh token starts sign-in
    Given a signed-in owner whose refresh token identity-service refuses
    When the browser follows the edge redirect to resume with return_to /history
    Then it is redirected to /api/v1/auth/login?return_to=%2Fhistory and the session is cleared

  Scenario: Resume never redirects off-site
    Given a signed-in owner
    When the browser follows the edge redirect to resume with return_to https://evil.example
    Then it is redirected to /

  Scenario: A non-owner never receives a site cookie
    Given the identity sandbox with an owner
    When a different verified account completes login and callback
    Then the response is 403 Problem Details and sets no lw_site cookie

  Scenario: Rotation keeps sessions valid and retire removes the old key
    Given a key ring with one active kid in fake SSM and edge stores
    When rotate and then retire with no grace period run
    Then a cookie from the old kid verifies after rotate but not after retire, the new kid verifies throughout, and no secret is printed
