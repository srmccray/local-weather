Feature: Water-year rain against normal (US-0027)

  Scenario: Rain since October 1 against the normal to date
    Given CoCoRaHS rain of 2 mm a day since 2026-10-01 and a normal of 1 mm a day
    When the owner calls `GET /api/v1/climate/water-year` for 2026-12-24
    Then the total is the sum since October 1 at 200% of normal, with every day from CoCoRaHS

  Scenario: Wettest and driest complete Coupeville water years
    Given CoCoRaHS rain of 2 mm a day since 2026-10-01 and a normal of 1 mm a day
    And Coupeville water years 1950 to 1960 with one incomplete year
    When the owner calls `GET /api/v1/climate/water-year` for 2026-12-24
    Then the wettest and driest are complete years and this year ranks among them

  Scenario: climate.json carries the water year
    Given CoCoRaHS rain of 2 mm a day since 2026-10-01 and a normal of 1 mm a day
    When a collector run publishes the read models
    Then `climate.json` has the water year through today
