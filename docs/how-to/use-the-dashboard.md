# Use the dashboard

The dashboard at `/` reads only the published read models under `/data/` (TASK-0031), so a page view never reaches the API or wakes the database. Each card refreshes every 5 minutes and when the tab comes back into view.

## Header controls

- **US / Metric** switches every value between °F, mph, inHg and inches, and °C, m/s, hPa and millimetres. Values arrive in SI units (ADR-0022) and are converted only in the browser.
- **System / Day / Night** picks the theme. Under `System` the page turns to the night theme between civil dusk and civil dawn from `almanac.json`, re-checked every minute. `Day` and `Night` override it.

Both choices are remembered in this browser only.

## Now

The hero shows the primary station's latest observation. The chip under the heading (`12 min ago · Port Townsend`) turns to the warning style after 90 minutes and says "stale" after 3 hours. When a refresh fails, the hero keeps the last data and says so.

## Next 48 hours

The chart shows temperature (solid) and dew point (dashed), the chance of rain as bars (with the amount where an hour has at least 0.01 in), and wind (solid) and gust (dotted) with direction arrows every 3 hours. Night, from sunset to sunrise, is shaded. The caption says when rain starts, or when it stops if it is raining now.

To read an hour:

- **Keyboard:** Tab to the chart, then use ← and → to move one hour, and Home and End to jump to the ends. A screen reader announces the hour, for example "3 PM: 47 °F, rain 70%, wind S 12 gusting 20 mph".
- **Mouse:** hover over the chart.
- **Touch:** tap or drag across the chart.

With reduced motion requested, the crosshair jumps to the hour instead of easing.

## Sun and moon

Sunrise, sunset, the daylight length with its change from yesterday, the morning and evening golden hours, and the moon's phase with the next new, quarter and full moons. All are computed at the town point (TASK-0022).
