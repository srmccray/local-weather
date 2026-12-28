# The 2027 front-end UX review

This review covers the dashboard as built after PRD-0011, Groups R to T. It looks for what still makes the everyday questions slow or hard to read. It is [SPIKE-0094](../project/backlog/complete/0094-spike-review-the-dashboard-against-peer-apps.md) for [PRD-0015](../project/product/accepted/prd-0015-frontend-ux-review-against-peer-apps.md), run on 2026-12-28.

## How it was measured

- **Fixtures only.** A throwaway Playwright spec ran against the e2e fixtures, so no real readings or locations appear. It used two sizes, 412 × 915 (phone) and 1280 × 800 (desktop). It ran by day and by night: the System theme follows the sun, so night is what gives the dark palette.
- **What it recorded:**
  - page height, and what sits on the first screen
  - headings, Tab stops, and whether a focused control hides under the sticky header
  - every control under 24 × 24 px
  - the rendered height of every SVG text label
  - overflow at 320 px wide, at 200 % text, and with WCAG 1.4.12 text spacing
- **Heuristics.** Nielsen's ten heuristics, applied to the screenshots.

## What the numbers say

| Measure | Phone | Desktop |
|---|---|---|
| Page height | 6,716 px (7.3 screens) | 3,263 px (4.1 screens) |
| First screen | alert banner, Now card (temperature, conditions, wind, nowcast) | alert banner, Now, Next 48 hours, 7-day outlook, Good day for… |
| Tab stops | 39 | 39 |
| Focus hidden by the sticky header | 0 | 0 |
| Controls under 24 × 24 px | 370 (365 heatmap cells) | 370 |
| Smallest chart text | 4.6–5 px (tide labels, meteogram axes) | 5 px |

## The four tasks on this site

| Task | Phone | Desktop | Where the answer is |
|---|---|---|---|
| Should I take a jacket? | 0 taps, first screen | 0 taps | Temperature, feels-like, nowcast line, today's high and low |
| When does the rain start? | 0 taps within 2 h; one scroll beyond | 0 taps | The nowcast sentence, then the 48-hour headline ("Rain likely after 5 PM") |
| Is tonight a king tide? | 1 tap (Coast), then the list | 1 tap | A 5 px chart label, or the list below the chart (F3) |
| What were the last 30 days like? | 1 tap (Climate), then about 1 screen of scrolling and reading 30 cells | 1 tap | The 365-cell heatmap only; no summary (F5) |

## Peers

Four of the eight peers are phone-only: Apple Weather, Carrot Weather, Flowx and a tide app. Time-to-answer needs a person with a phone, so this table is for the owner to fill in. Count taps from the app's opening screen, and time from opening until the answer can be read.

| App | Jacket | Rain start | King tide tonight | Last 30 days | Notes |
|---|---|---|---|---|---|
| This site (phone) | 0 taps | 0 taps | 1 tap + list | 1 tap + scroll | measured above |
| Apple Weather | | | | | |
| Carrot Weather | | | | | |
| meteoblue | | | | | |
| Windy | | | | | |
| Weather Underground | | | | | |
| Flowx | | | | | |
| NWS forecast page | | | | | |
| Tides Near Me (or similar) | | | | | |

A peer that answers a task faster than this site gets a candidate slice under PRD-0015.

## Findings, ranked

1. **F1, high: chart labels are unreadable (TASK-0095).**
   - The tide and 48-hour charts draw 10-unit labels in a 720-unit `viewBox`. A 330 px card scales them to 4.6–5 px: the tide times, the king-tide label and the meteogram axes.
   - Heuristics: visibility of system status, and recognition over recall. The chart is there to be read, and at that size it can't be.
2. **F2, high: tap targets under 24 px (WCAG 2.2 SC 2.5.8, TASK-0096).**
   - The heatmap's 365 day cells are 14 × 14 px and touch each other.
   - The Good day for… window buttons are 21 px tall.
3. **F3, medium: the king tide is not said in words (TASK-0097).** The tide summary reads "Now 9.1 ft and rising". A king high appears only as a chart label and a list item.
4. **F4, medium: the alert banner repeats itself (TASK-0098).**
   - The bold event name is followed by the NWS headline, which repeats the event, its dates and the issuing office.
   - Heuristic: aesthetic and minimalist design.
5. **F5, medium: the last 30 days have no summary (TASK-0099).** On a phone the heatmap is about 6 screens down, and the answer means reading 30 coloured cells against a legend.
6. **F6, low: the phone hero spends a row on the wind compass alone.** That's about 90 px of the first screen. Not filed yet.

## Checked and fine

- **Focus not obscured (SC 2.4.11).** No focused control hid under the sticky header or the section nav, by day or night.
- **Reflow (SC 1.4.10).** The page never scrolls sideways at 320 px or at 200 % text. The radar crops its tile map by design. The heatmap scrolls within its own region, which the criterion allows for content that needs two dimensions.
- **Text spacing (SC 1.4.12).** Nothing visible clips. The only hits were `visually-hidden` table captions.
- **Headings.** A nested H2 belongs to a closed `<dialog>`, which is outside the accessibility tree until opened.
- **First screen.** The jacket and rain-soon questions are answered without a tap. The nowcast strip, temperature and feels-like are all above the fold on a phone.
