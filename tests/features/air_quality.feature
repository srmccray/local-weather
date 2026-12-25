Feature: Air quality and wildfire smoke (US-0015, TASK-0015)

  Scenario: AQI maps to the EPA category
    Given an Open-Meteo fixture with US AQI 151
    When the owner calls `GET /api/v1/air-quality`
    Then the category is `Unhealthy` with colour `#FF0000`

  Scenario: AirNow is optional
    Given no AirNow key configured
    When the collector runs
    Then only Open-Meteo is collected, the run succeeds, and freshness lists no `airnow` source

  Scenario: An observed AirNow reading wins over the model
    Given an AirNow key and the recorded AirNow fixture observed within the last hour
    When the owner calls `GET /api/v1/air-quality`
    Then `current.kind` is `observed`, `current.aqi` is the highest pollutant AQI, and `dominant` names that pollutant

  Scenario: The AirNow key never leaves the request
    Given an AirNow key
    When the collector runs and archives the payloads
    Then neither the archived batch nor the log output contains the key
