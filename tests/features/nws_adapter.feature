Feature: NWS provider adapter (US-0009)

  Scenario: Adapter normalizes an NWS observation
    Given the recorded K0S9 latest-observation fixture
    When the fake adapter fetches the latest observation
    Then temperature is in degC, wind in m/s, the timestamp is UTC, and the source is "nws:K0S9"

  Scenario: Missing values stay missing
    Given a fixture where windGust.value is null
    When the observation is normalized
    Then gust is None, never 0

  Scenario: Forecasts and alerts come back normalized for the Greenbank grid
    Given the fixture-mode NWS adapter
    When it fetches the hourly forecast and Island County alerts
    Then hourly periods are UTC with temperature in degC and wind in m/s
    And alerts carry their event, severity and affected zones

  Scenario: Fixture mode cannot reach the live API
    Given the fixture-mode NWS adapter
    When it requests an absolute api.weather.gov URL
    Then the request is blocked before leaving the machine
