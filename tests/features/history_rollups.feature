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
