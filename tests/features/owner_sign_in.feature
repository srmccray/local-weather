Feature: Owner-only sign-in through identity-service (US-0007)

  Scenario: Owner signs in with Google through identity-service
    Given the identity sandbox seeded with local-weather-web
    When the owner completes /api/v1/auth/login -> callback
    Then GET /api/v1/auth/me returns the owner's sub and session cookies are HttpOnly; Secure; SameSite=Lax

  Scenario: Owner sees precise location
    Given a signed-in owner session
    When calling GET /api/v1/location?precision=exact
    Then the full configured coordinates are returned
    And an anonymous call with precision=exact answers 401

  Scenario: A non-owner account is refused
    Given OWNER_EMAILS lists only the owner
    When a different verified Google account completes the callback
    Then the API answers 403 as RFC 7807 Problem Details and sets no session cookies

  Scenario: Mutations without CSRF token are rejected
    Given a signed-in session
    When a POST arrives without X-CSRF-Token
    Then the API answers 403 as RFC 7807 Problem Details
