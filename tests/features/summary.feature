Feature: Today in a sentence (US-0064)
  The hero says what matters in the next day in at most three clauses,
  published in now.json for the web to phrase in the owner's units.

  Scenario: Rain onset leads the sentence
    Given hourly fixtures with rain starting at 23:00 and gusts to 30 mph at 08:00
    When the read models publish
    Then the summary reads rain from about 11 PM, then gusts to 30 mph tomorrow morning

  Scenario: A warning always comes first
    Given an active Gale Warning and rain this evening
    When the read models publish
    Then the first clause is the warning

  Scenario: A quiet day says so
    Given hourly fixtures that stay dry and calm with a king tide at 19:48
    When the read models publish
    Then the summary is dry and calm, then the king tide
