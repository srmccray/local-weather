---
id: SPIKE-0126
title: 'SPIKE: Measure the phone first screen and pass every card'
status: Graduated
prs: ["#108"]
dependencies: []
governing_adrs:
- ADR-0027
- ADR-0003
governing_prds:
- PRD-0021
governing_stories: []
target_bc: web
target_release: M20
hypothesis: On a 412 × 915 phone, the hero can give up enough height, without dropping a value, for the 48-hour headline to reach the first screen, and the remaining phone defects are a short, fixable list.
timebox: 0.5d
persona: Wren
slice_type: spike
---

# SPIKE-0126: Measure the phone first screen and pass every card

## Hypothesis
On a 412 × 915 phone, the hero can give up enough height, without dropping a value, for the 48-hour headline to reach the first screen. The remaining phone defects are a short, fixable list.

## Method (timebox half a day, 2026-12-29)
1. **Measure.** A throwaway Playwright probe on the e2e fixtures (`everything()`, one Coastal Flood Advisory) recorded the box of each hero block and the 48-hour headline at 360 × 800 and 412 × 915.
2. **Screenshot.** Each card at 360 px, with reduced motion so none is caught mid-fade.
3. **Read the code.** `Hero.tsx`, `WindCompass.tsx` and `styles/hero.css`. The hero has no phone rule: `.hero-main` is a wrapping flex row, and `.hero-facts` is `auto-fit, minmax(8rem, 1fr)`.

## Findings
- **The 48-hour headline misses the first screen at 412 × 915.**
  - The headline (`.next48-caption`) starts at 940 px; the screen ends at 915.
  - The hero is 671 px tall at both widths.
  - With no alert banner the headline would start at about 872 px, so the alert banner is what pushes it out, and a tighter hero must leave room for one.
- **Where the hero's height goes (412 px):**
  - `.hero-top` (heading and freshness): 82 px.
  - `.hero-main`: 165 px. The temperature and condition share a row (56 px). The **wind compass wraps onto a row of its own** (85 px plus its text line), with the right half of the hero empty. This is UX review F6.
  - The summary and the nowcast strip: about 175 px.
  - `.hero-facts`: 183 px. Five facts in two columns make three rows. **"Rain today —" fills the third row alone**, and the **"+6°F vs normal" chip wraps under "Today"**, adding a line.
- **The freshness line at 360 px.** "Port Townsend · 3 h 5 min ago" wraps, so **"ago" sits alone** on a second line, with "stale ?" floating beside it.
- **Other cards at 360 px:**
  - **Tides.** The **"King tide" badge drops onto a line of its own** under its high ("High Tue, Dec 29 1:38 AM, 13.6 ft").
  - **The last year.** **The "Open" button wraps under** the date field.
  - **Next 48 hours.** **The chance axis's "100%" and "0%" labels overlap the plot's right edge** and the chance line's end.
  - **Unchanged.** The 7-day outlook (its 70 % column fits at 360), marine, the Sky card, normals and records, the water year, the garden and the verification card all read cleanly.
  - **Left as is.** The alert banner takes two lines at 360 ("Coastal Flood Advisory" / "Admiralty Inlet"). Shortening it would drop the area, so it stays.

## Recommendation
- **Wind beside the conditions** (phones, below the 56rem container breakpoint):
  - The compass shrinks to 3.5rem and joins the condition column under "Feels like", with its speed and gust text beside it.
  - That saves about 90 px, and desktop is unchanged.
- **Facts in three columns** on phones, with a smaller gap, so five facts take two rows. The normal chip sits inline after the high and low, and wraps only as a unit. That saves about 60 px.
- **The freshness line keeps its age whole** ("3 h 5 min ago" never splits), and the chip and its "?" stay together.
- **Guard the outcome in Playwright:**
  - at 412 × 915 with one alert banner, the headline's bottom is inside the first screen
  - at 360 and 412 no hero value sits alone on a line
  - every hero value present before is still present
- **The three card defects:**
  - the King tide badge goes inline
  - the date row keeps the field and the button together
  - the chance labels move inside the plot's padding

## Decision
Graduated into ADR-0037 and Group AA (Milestone 20):
- TASK-0127: put the wind beside the conditions on phones
- TASK-0128: tighten the phone hero so the 48-hour headline is on the first screen
- TASK-0129: fix the phone pass findings
