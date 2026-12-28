# Garden numbers: frost, degree days and chill hours

The Garden features (PRD-0012) use a few long-established rules of thumb. ADR-0029 records the choices, and SPIKE-0080 records the research. All of them are computed at the town point (ADR-0021).

## Frost tonight (TASK-0081)

The NWS frost advisory band for the Pacific Northwest is a shelter (2 m) low of 33–36 °F on nights with good radiational cooling. On clear, calm nights, grass and leaves cool several degrees below the air at 2 m. So the same 34 °F low frosts under a clear, still sky and does not under cloud or wind. The levels are:

| Level | Tonight's 2 m temperature |
|---|---|
| Killing | 24 °F or below |
| Hard | 28 °F or below |
| Light | 32 °F or below, or 36 °F or below in an hour with sky cover ≤ 30 % and wind ≤ 2.2 m/s (5 mph) |

The night runs from 18:00 to 10:00 local, and frost starts at its first qualifying hour. The dew point decides whether the frost is visible. At or below 0 °C it forms a white frost; above that, the air is too dry and the freeze leaves little visible deposit. The card shows frost all year, because winter crops matter too, unlike NWS products, which stop in October.

## Growing degree days (TASK-0082)

Base 50 °F, modified method, the one used for corn and most vegetables:

1. Cap the day's high at 86 °F, and raise the high and the low to 50 °F if either is below.
2. GDD = (high + low) / 2 − 50.

For example, a 70 °F / 45 °F day is (70 + 50) / 2 − 50 = 10 GDD. Totals run from January 1. The normal applies the same formula to the 1991–2020 daily normals over the same days, so "ahead of normal" compares like with like.

## Chill hours (TASK-0082)

The 0–45 °F model counts hours at or below 45 °F since November 1. Fruit trees need a cultivar-specific number of them before they will bloom well. Hours come from ERA5 at the town point. ERA5 lags about five days, so the newest hours come from the CWOP station C1035 and are shown as estimated; they can shift slightly once ERA5 catches up. There is no published chill-hour normal for Greenbank, so none is shown.

## Good day for… (TASK-0084)

Each activity is a row of rules, all of which must hold in every hour of a window:

| Activity | Every hour | Context | Shortest window |
|---|---|---|---|
| Mowing | dry (chance of rain under 20 % and no precipitation), daylight | no hour with 0.25 mm or more in the 24 h before, observed or forecast | 2 h |
| Painting | dry, 10–32 °C (50–90 °F), humidity under 85 %, daylight | — | 4 h |
| Kayaking | wind at most 4.5 m/s (10 mph), gusts at most 6.7 m/s (15 mph), daylight | a rising tide (after a low, before the next known high), no small craft advisory or stronger for PZZ133/PZZ134 | 2 h |

The middle of the hour must be between sunrise and sunset. A window is the longest run of consecutive hours that keeps every rule. Its end names the first rule the next hour breaks, for example "humidity" or "falling tide". Past the last known tide turn, the tide is treated as unknown, so no kayaking window reaches into it.
