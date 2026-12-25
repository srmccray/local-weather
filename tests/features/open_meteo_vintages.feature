Feature: Open-Meteo multi-model forecast vintages (US-0012, TASK-0049)

  Scenario: One call stores a vintage per model
    Given the recorded Open-Meteo fixture
    When the open-meteo source is collected
    Then four vintages exist, HRRR and HRDPS stop where their values end, and the ECMWF hourly forecast serves 168 hours

  Scenario: An unchanged model run is not stored twice
    Given the open-meteo source was collected from the fixture
    When it is collected again 3 hours later with the same payload
    Then each model still has one vintage

  Scenario: The request uses the town point
    Given precise home coordinates are configured
    When the open-meteo source is collected
    Then the request's latitude and longitude are 48.09 and -122.58

  Scenario: An unknown model is refused
    Given the open-meteo source was collected from the fixture
    When the owner asks for model "not_a_model"
    Then the API answers 422
