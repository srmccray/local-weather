Feature: Marine conditions for Saratoga Passage and Admiralty Inlet (US-0024)

  Scenario: Marine card shows the zone forecast
    Given recorded `PZZ133` and `PZZ134` zone forecasts
    When a client calls `GET /api/v1/marine`
    Then each zone has its periods in order with the text, the parsed wind and waves, and the zone name

  Scenario: Small-craft advisory surfaces on the card
    Given an active Small Craft Advisory for PZZ133 in the alert feed
    When the marine read model is published
    Then `marine.json` and `GET /api/v1/marine` carry the advisory and no land-only alert

  Scenario: Model waves are labelled as a model
    Given the recorded Open-Meteo marine response
    When the marine read model is published
    Then `marine.json` has 24 upcoming hours of wave height and sea temperature marked `model`

  Scenario: A failed zone fetch keeps the other zone
    Given PZZ134 answers 500
    When `nws-marine` runs
    Then the run is partial and PZZ133's forecast is stored
