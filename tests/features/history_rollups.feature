Feature: Daily rollups and the history read model (US-0025)

  Scenario: DST day rolls up 23 hours
    Given hourly observations across the March DST change
    When the rollup runs
    Then that local day aggregates 23 hourly samples

  Scenario: Fall-back day rolls up 25 hours
    Given hourly observations across the November DST change
    When the rollup runs
    Then that local day aggregates 25 hourly samples

  Scenario: Rollups land in the history read model
    Given a day of recorded airport observations
    When a collector run writes them
    Then `history.json` has that local day from `nws-observed` with its high, low, mean, rain and gust, and the Coupeville normal

  Scenario: Backfilled days fill the rest of the year
    Given ERA5 and CoCoRaHS days and no observations for them
    When the owner calls `GET /api/v1/history/days`
    Then temperatures come from ERA5 labelled modelled and rain from CoCoRaHS

  Scenario: A partial observed day yields to ERA5
    Given an ERA5 day and an nws-observed rollup of 8 hours for the same local day
    When the owner calls `GET /api/v1/history/days`
    Then the day's temperature comes from ERA5 labelled modelled

  Scenario: A full observed day still wins
    Given an ERA5 day and an nws-observed rollup of 23 hours for the spring DST day
    When the owner calls `GET /api/v1/history/days`
    Then the day's temperature comes from nws-observed
