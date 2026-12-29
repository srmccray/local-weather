Feature: Tonight's dark, clear window and the aurora watch (US-0124)
  As Wren, I want the darkest clear window tonight, and whether aurora is possible,
  so I know if it is worth going outside.

  Scenario: A clear new-moon night has a window
    Given 10 % cloud from 23:00 to 03:00 and a new moon
    When tonight is worked out
    Then the stargazing window is 23:00 to 03:00
    And with 80 % cloud there is none

  Scenario: A strong Kp forecast after dusk is an aurora watch
    Given a Kp forecast of 6.33 from 22:00 tonight
    When tonight is worked out
    Then aurora is possible from 22:00 with Kp 6.33, not high in the sky
    And with Kp 4 there is no aurora watch

  Scenario: A June night with no astronomical darkness has no window
    Given a clear night at the June solstice
    When tonight is worked out
    Then there is no stargazing window

  Scenario: The stored Kp forecast reaches almanac.json
    Given a stored Kp of 8 from 22:00 tonight
    When the read models are published from the database
    Then almanac.json says aurora is possible and may be high in the sky
