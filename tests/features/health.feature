Feature: Health frontdoor (US-0001)

  Scenario: Health frontdoor reports the running service
    Given the API is running with version "9.9.9"
    When a client calls GET /healthz
    Then the response is 200 with status "ok" and version "9.9.9"
