# Use the dashboard

The dashboard at `/` reads only the published read models under `/data/` (TASK-0031), so a page view never reaches the API or wakes the database. Each card refreshes every 5 minutes and when the tab comes back into view.

## The profile menu

Your initial, top right, opens the profile menu. On a phone it slides up from the bottom over a dimmed page. Tap the page, the bar at the top, or press Escape to close it. From the top:
- **Who is signed in.** Your email, with a line for the service status.
- **Display.** Units, theme, forecast and backdrop, described below.
- **Data explorer.** Opens the stored data behind the cards.
- **Sign out.** Last, on its own.

- **US / Metric** switches every value between °F, mph, inHg and inches, and °C, m/s, hPa and millimetres. Values arrive in SI units (ADR-0022) and are converted only in the browser.
- **System / Day / Night** picks the theme. Under `System` the page turns to the night theme between civil dusk and civil dawn from `almanac.json`, re-checked every minute. `Day` and `Night` override it.
- **Best / NWS** picks the forecast. `Best` shows the source that has forecast this house best (see [where the forecast comes from](#where-the-forecast-comes-from)). `NWS` always shows the National Weather Service's own numbers.

Your choices are remembered in this browser only.

## Alerts

When NWS has an active alert for the area, a banner above the hero shows the most significant one (warnings, then watches, then advisories), with when it ends and where, such as "Gale Warning until 4 PM tomorrow Admiralty Inlet", and "+2 more" when there are others. Select it to read every alert's full text and instructions; Escape or **Close** returns. New alerts are announced politely.

## Now

The hero shows the primary station's latest observation. The chip under the heading (`12 min ago · Port Townsend`) turns to the warning style after 90 minutes and says "stale" after 3 hours. When a refresh fails, the hero keeps the last data and says so. On a phone the wind compass sits beside the conditions, under "Feels like", rather than on a row of its own (TASK-0127). On a 320 px phone, or with large text, it goes back below the temperature. The facts take two rows on a phone: humidity, dew point and rain today, then pressure and today's high and low with its "vs normal" chip. On a 412 × 915 phone the Next 48 hours headline ("Rain likely after 6 AM tomorrow") is on the first screen, even with an alert showing (TASK-0128).

## Next 48 hours

The chart shows temperature (solid) and dew point (dashed), the chance of rain as bars (with the amount where an hour has at least 0.01 in), and wind (solid) and gust (dotted) with direction arrows every 3 hours. Night, from sunset to sunrise, is shaded. The caption says when rain starts, or when it stops if it is raining now.

To read an hour:

- **Keyboard:** Tab to the chart, then use ← and → to move one hour, and Home and End to jump to the ends. A screen reader announces the hour, for example "3 PM: 47 °F, rain 70%, wind S 12 gusting 20 mph".
- **Mouse:** hover over the chart.
- **Touch:** tap or drag across the chart.

With reduced motion requested, the crosshair jumps to the hour instead of easing.

## Sun and moon

Sunrise, sunset, the daylight length with its change from yesterday, the morning and evening golden hours, and the moon's phase, when it rises and sets today ("Moon sets 7:10 AM, rises 1:30 PM", only those that happen today), and the next new, quarter and full moons. All are computed at the town point (TASK-0022, TASK-0123).

On a night worth going out, two lines can lead the card (TASK-0125):
- **"Aurora possible tonight: Kp 6+ forecast from 10:00 PM. Look north."** SWPC forecasts Kp 6− or more (a G2 storm) during tonight's darkness. Greenbank sits near the oval's southern edge, so look low on the northern horizon. At Kp 8− or more it adds "It may be high in the sky".
- **"Clear and dark 11:00 PM–3:00 AM; moon sets 12:40 AM."** This is the longest run of whole hours with the sun 18° down, under 20 % forecast cloud, and the moon down or under 25 % lit. The moon note says what bounds the window: "moon sets", "moon rises", "no moon" or "thin moon".

On a quiet night neither line shows. Kp comes from the SWPC forecast every 3 hours, and cloud from the forecast in use.

## 7-day outlook

Each row shows the day, an icon for the NWS wording, the chance of rain, and the low and high. The bars share one scale, from the week's lowest low to its highest high, so a warm day stands out at a glance. Open a row for the NWS day and night narrative. The link below the list opens the NWS Seattle forecast discussion.

## Tides

The curve shows Greenbank's predicted tide from 6 hours ago to 42 hours ahead, with each high and low time. Night is shaded. The marker and the line above the chart give the height now and whether it is rising or falling. The curve between a high and a low is the standard cosine approximation, within a few centimetres of NOAA's 6-minute predictions.

- **King tide** marks a high in the top 2% of the coming year's predicted highs. When one comes within 24 hours, a line under the current height says so, such as "King tide tonight at 12:51 AM, 13.6 ft". "Tonight" covers 6 PM to 6 AM.
- **Coastal Flood** appears while NWS has a Coastal Flood alert out. Select it for the full text.
- The line under the chart gives the latest Port Townsend surge (observed minus predicted). Greenbank has no tide gauge. When the surge is at least 0.1 m, a dashed line adds it to the prediction as an estimate.

## Marine

The marine card covers the two waters beside Greenbank: Saratoga Passage and Holmes Harbor to the east (NWS zone PZZ133) and Admiralty Inlet to the west (PZZ134). For each it shows the next NWS period's wind in knots and waves in feet, as NWS writes them. Open **Full forecast** for every period's text.

Below that are the model's wave height now, a sparkline of the next 24 hours and the sea-surface temperature. These come from Open-Meteo Marine, whose coastal accuracy is limited: they are a model, not for navigation. Any active Small Craft Advisory or Gale Warning for either zone is shown at the top of the card.

## Radar

The radar card loops the last two hours of RainViewer radar over Whidbey Island, one frame every 10 minutes, and pauses for a moment on the newest frame. KATX, the NWS radar on Camano Island, is a few kilometres from Greenbank, so the coverage is good. Use **Pause**/**Play**, or drag the slider to step through the frames. The time under the map is when that frame was taken. If your system asks for reduced motion, the card shows the newest frame and does not play until you press **Play**.

The map is fixed. RainViewer serves this area at regional zoom only, so the view does not pan or zoom. If RainViewer is unreachable, the card says "Radar unavailable" and still draws the coastline.

## The last year

Its first line sums up the last 30 days: the mean temperature against normal, the rain against normal for the same days, and any days with no record, such as "Last 30 days: +2°F vs normal · 3.1 in of rain (normal 4.2 in) · 5 days missing".

The calendar shows the last 366 days as weeks, Monday at the top. **Temperature** colours each day by its mean against the 1991–2020 Coupeville normal: blue is colder and red is warmer, with steps at 1, 3 and 5 °C. **Rain** shades by the day's total. Hollow days have no record. On a phone the calendar scrolls sideways and opens at the newest weeks.

Select a day, or move with the arrow keys (up and down by day, left and right by week) and press Enter. The cells are small, so **Open a day** below the legend takes any date in the year instead. A drawer shows the day's high, low, rain, gust, heating and cooling degree days, and the normal, and says where each value came from. From 2026-12-25 on, temperatures are our own observations ("observed at KNUW"). Before that they are ERA5 (modelled). A day our observations cover for fewer than 18 hours, such as the first evening or one cut short by an outage, uses ERA5 or Coupeville instead. When nothing else covers it, it says how much it saw, such as "observed at KPAE, 7 of 24 hours". Under the legend, a line says how far ERA5 reaches, such as "ERA5 through Dec 18; 5 recent days pending". ERA5 runs about five days behind, so a few hollow recent days are normal. If a hollow day is a week old, the line turns red ("3 days missing"), and an alarm emails you after a day of it, because the daily top-up has stopped. Rain comes from the CoCoRaHS Greenbank gauge where it reported.

## Normals and records

The chip beside today's high and low in **Now** shows how today's high so far compares with the 1991–2020 normal for the date, such as `+6°F vs normal`.

The **Normals and records** card gives the date's normal high and low, and the record high and low with their years. A record that several years share says "tied", with the most recent year. The records come from Coupeville's weather station, which observed from 1895 until 2020, and they are labelled with that period. When today's high beats the record in whole degrees, the card says **New record** with the old value and year. The chart shows this month's daily highs and lows against the normal range. Bars from our own observations are blue, and modelled (ERA5) days are grey.

## The water year

Rain here is counted by **water year**, which starts on October 1 and is named for the year it ends in. The **Water year** card shows the total since October 1 and its share of the normal to date, such as `14.2 in since Oct 1 · 120% of normal`. The solid line is this year and the dashed line is the 1991–2020 normal. When enough Coupeville years are complete, the card also ranks this year so far against them and names the wettest and driest. Each day's rain comes from the CoCoRaHS Greenbank gauge where it reported, else from our airport observations or ERA5, and the card lists how many days came from each. Days with no report add nothing and are counted.

## Who forecasts best?

The last card in Climate scores each forecast source against what the airport stations recorded over the last 90 days. It is rebuilt nightly by the `verify` job ([verification](../reference/verification.md)).

- **Headline.** The source with the lowest average temperature error at 24 h, and which way it leans, for example "Best at 24 h: ECMWF, off by 1.1°F on average (runs 0.4°F warm)".
- **Table.** One row per source and one column per lead (24, 48 and 72 h). ▲ means it runs warm and ▼ cool, and the best cell in each column says "best". A "—" with "n = 10" means fewer than 24 matched hours so far.
- **Rain.** One bar per source at 24 h, measured from a centre line that means "no better than the usual chance": right of the line is better, left is worse.
- **Early on.** Until any source has 24 matched hours, the card says "Scoring needs more data" and counts the days so far against about 90.

The footnote names the stations and the window. The scores describe the past, so treat them as a model, not a guarantee.

### Where the forecast comes from

Each night the scores also choose which source the 48 hours, the 7 days and the summary use, for temperature and for rain chance ([how it is chosen](../reference/verification.md#how-the-forecast-source-is-chosen-task-0118-adr-0035)).
- **Under the 48-hours heading** a line says where temperature comes from, for example "Temperature from ECMWF, best over the last 90 days, adjusted −0.9°F". The adjustment removes how warm or cool that source usually runs here. A rain chance line appears only when it comes from a source other than NWS.
- **While there is too little data** the line says so, for example "Temperature from NWS: 3 of 14 days scored". A source needs 14 scored days, and it must beat the one in use by a clear margin, so the choice changes rarely.
- **If the chosen source's forecast goes out of date**, the line says "from NWS for now" until it is fresh again.
- **On this card**, "In use" marks the row whose numbers you are seeing, and a short list gives the reason for each variable.
- **To always see NWS**, choose `NWS` under Forecast in the profile menu.

## Read the Garden card

The Garden card in the Climate section shows the season so far and the soil:

- **Growing degree days** since January 1, against the 1991–2020 normal, for example "1,234 GDD since Jan 1, 120 ahead of normal". The method is base 50°F, capped at 86°F. With Metric units the same number shows in °C-days.
- **Chill hours** since November 1 at or below 45°F, the count fruit trees need before they bloom well. The newest few days come from the CWOP station while ERA5 catches up, and are marked estimated.
- **Soil at 6 cm**: the temperature now and a daily mean for the coming days. Many seeds want warm soil, for example beans at 60°F, so sow by this rather than by the calendar.

Tonight's frost risk appears in the hero sentence, for example "Frost likely after 2 AM (low 31°F, clear and calm)". [Garden numbers](../explanation/garden-numbers.md) explains the rules.

## Rain in the next two hours

Under the hero sentence, a strip of 8 bars shows the next 2 hours of rain, one bar per 15 minutes, with a sentence:

- "Light rain starting in about 15 min, easing by 3:40 PM": the start (rounded to 5 minutes) and when it eases.
- "Moderate rain now, continuing past 5:15 PM": it is raining and the models see no end within 2 hours.
- "Showers possible in the next 2 hours": scattered cells, or the two models disagree. No start time is given, because none would be honest. "(low confidence)" marks an unsure nowcast.
- "No rain in the next 2 hours". While a flood or winter alert is active for Island County, it reads "No rain shown in the next 2 hours; a Flood Watch is in effect" instead.

It refreshes every 15 minutes and disappears when it is more than 45 minutes old. [The rain nowcast](../explanation/rain-nowcast.md) explains where it comes from.

## Plan an outdoor job

The 7-day outlook ends with **Good day for…**: the next window for mowing, painting and kayaking, for example "Painting: tomorrow 11 AM–4 PM".

1. Find the activity. Its time is the first run of forecast hours that keeps every rule for it, at least as long as the job needs: 2 hours for mowing and kayaking, 4 for painting.
2. Select the time to open that day's detail sheet, and check the hourly chart, the narrative and the tides.
3. If no window fits, the line says why. For example, "No kayaking window fits this week: a small craft advisory is up."

The rules are listed in [Garden numbers](../explanation/garden-numbers.md#good-day-for-task-0084). Mowing also waits out 24 hours after measurable rain, observed or forecast.

## Choose a backdrop

Open the profile menu (your initial, top right). Under **Display**, each backdrop is a tile with a small preview above its name, and the chosen tile has a check mark. Pick one:

- **Live sky.** A sky behind the whole page that follows the hero's: the sun's phase, the cloud and the rain. On a clear night it shows stars, and while it rains or snows the rain or snow falls past the page. Its motion stops while the tab is hidden.
- **Seasons.** The same sky with low hills along the bottom, both tinted by the time of year: winter slate, spring green, summer gold and autumn rust, blending day by day.
- **Tideline.** Slow waves along the bottom of the page that sit higher at high water and lower at low water, following the local tide predictions. They grow taller with rougher water and move faster in a stronger wind.
- **Minimal.** The plain page. This is the default.

With a backdrop, the cards are slightly see-through so it shows softly behind them; with "reduce transparency" set on your device they stay solid. The choice is kept on this device. With "reduce motion" set on your device, the backdrop stays still.

## Explore the data

Open the profile menu and choose **Data explorer** to see the stored data behind the cards.

1. **Variable.** Pick a station observation, such as temperature or wind gust, or a daily-history value, such as daily high or daily rain.
2. **Stations.** Tick up to four. For daily values these are the history sources: ERA5, ACIS Coupeville, CoCoRaHS Greenbank and our own rollups.
3. **Range.** Pick a preset (24 h, 7 d, 30 d, 1 y or All), or set From and To dates.

The address bar holds the whole view, so bookmarking it, or reloading, brings back the same chart. **← Dashboard** or Back returns to the cards.

## Install and offline

On an iPhone, open the site in Safari, tap **Share**, then **Add to Home Screen**. On Android, open it in Chrome and choose **Install app** (or **Add to Home screen**) from the menu. It then opens full screen, like an app.

Once you have opened the dashboard online, it also opens with no connection. It shows the last data it saw, under a notice such as `Offline · showing data from 07:40`, and refreshes itself when the connection returns. While the server wakes from idle, grey placeholders show instead of a blank page. **Sign out** removes the saved data from the device.

