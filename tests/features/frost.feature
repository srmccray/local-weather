Feature: Frost risk tonight
  As Wren, I want a plain sentence when tonight brings frost, so I can cover the tender
  plants before bed, and only when it matters.

  Scenario: Frost on a clear, calm night
    Given a forecast night with a 30°F low, 10% sky cover and 1 m/s wind
    When the read models are published
    Then the summary has a light frost clause at the first frost hour
    And now.json says the night is clear and calm with a white frost

  Scenario: No frost under cloud
    Given a cloudy forecast night with a 33°F low
    When the read models are published
    Then there is no frost clause and no freeze clause
    And now.json's frost level is none

  Scenario: A hard freeze outranks the plain freeze clause
    Given a forecast night falling to 26°F under cloud
    When the read models are published
    Then the summary has a hard frost clause and no freeze clause
