---
id: SPIKE-0111
title: 'SPIKE: How other apps lay out account and settings menus'
status: Graduated
prs: ["#99"]
dependencies: []
governing_adrs:
- ADR-0027
- ADR-0031
governing_prds:
- PRD-0018
governing_stories: []
target_bc: web
target_release: M17
hypothesis: A grouped panel (identity, Display, destinations, Sign out), controls that reflow by container width instead of wrapping, preview tiles for the backdrop, and a bottom sheet with a scrim on phones fix every measured overflow without new settings or dependencies.
timebox: 1d
persona: Quinn
slice_type: spike
---

# SPIKE-0111: How other apps lay out account and settings menus

## Hypothesis
A grouped panel, controls that reflow by container width, preview tiles for the backdrop and a phone bottom sheet fix every measured overflow. No settings are added and no dependency is needed.

## Method (timebox 1 day, 2026-12-28)
1. **Measure today's menu.** A throwaway Playwright spec opened the menu at 320, 412 and 1280 px, in both themes, at 100 % and 200 % root text. For each control group it recorded overflow (`scrollWidth` past `clientWidth`), buttons split across lines, and labels that wrap.
2. **Survey peers.** Public documentation, design-system guidance and release notes for ten menus. Screenshots are described in words; no assets were copied.

## Findings: today's menu
| Width | Text | What breaks |
|---|---|---|
| 320 | 100 % | Backdrop overflows by 14 px; "Live sky" wraps |
| 320 | 200 % | Theme overflows by 123 px, Backdrop by 328 px; the panel is 1,201 px tall in an 860 px viewport |
| 412 | 100 % | "Live sky" wraps onto two lines |
| 412 | 200 % | Theme overflows by 31 px, Backdrop by 236 px; the panel is 1,053 px tall |
| 1280 | 100 % | Backdrop overflows by 16 px, cutting "Minimal" to "Minima" |
| 1280 | 200 % | Backdrop overflows by 10 px |

The results are the same in both themes. Beyond the overflow:
- The email is unlabelled grey text.
- The service chip floats on its own.
- "Data explorer" is a bare underlined link.
- Sign out has the same weight as the settings.
- On a phone the panel hangs from the header edge to edge with no scrim. It cannot scroll when it is taller than the screen.

## Findings: peers
1. **Apple Weather (iOS).** Units sit behind the location list's More menu, in their own list: temperature, wind, precipitation, pressure, distance. Each is a short list of choices, not a wide control, and "Use System Setting" is one choice among them. *Lesson:* a choice list scales where a segmented row does not.
2. **Apple HIG, segmented controls.** Segments are usually equal width, and the guidance is about five at most on iPhone. Content should be similar in size across segments. *Lesson:* our four backdrop labels (8, 7, 8 and 7 characters, plus a swatch) at equal width do not fit 20 rem. The HIG's own answer for longer content is a different control.
3. **Carrot Weather.** Settings are a grouped list with sections such as Units, Display and Layout. Layout sections show a preview of what each choice looks like before it is applied. *Lesson:* a visual setting earns a preview, not a dot.
4. **meteoblue (web).** A cogwheel in the upper right opens settings: units for temperature, wind and precipitation, and a colour theme when the site offers one. The choices are kept in a cookie. *Lesson:* a weather site's settings are few and per device, as ours are.
5. **Windy.app.** Main menu, then Settings, then Units, with forecast step and time zone beside them. Text size is the last item, five sizes. *Lesson:* grouping by kind (units, display) and putting rare choices last.
6. **GitHub's profile menu (September 2025 update).** It leads with the account (avatar, name, status), then quick links to appearance and accessibility settings. Links not tied to the user were removed, and sign out stays at the end. *Lesson:* identity first, destinations grouped, sign out last and quiet.
7. **Google's account menu.** A card under the avatar opens with the picture or initial and the email. "Manage your Google Account" comes next, then other accounts, then "Sign out", separated at the foot. *Lesson:* the initial and the email belong together as a header, and sign out sits apart from the rest.
8. **Auth0 and Sanity dashboards.** Both put light, dark and system theme in the profile menu. Geist's Theme Switcher and Frappe UI use one icon per option (sun, moon, monitor), each with its own `aria-label`. *Lesson:* a theme control can be compact with icons and labels, but the text label must remain for clarity.
9. **Material 3 bottom sheets.** Use a visible scrim with a modal sheet, and tapping the scrim dismisses both. A drag handle signals the sheet; when there is no drag gesture, put the header in the content rather than show a handle that does nothing. eBay's Playbook treats the handle as a dismissal target. *Lesson:* a phone sheet with a scrim, and a handle that is a real close button.
10. **movie-ranking-v2 (the owner's own app, screenshot 2026-12-28).** Pill toggles in a controls bar. It is a reference for the pill shape only. ADR-0027's Tideline identity keeps our own colours and type.

## Recommendation
A wireframe in words, top to bottom:

1. **Identity header.**
   - The same initial disc as the trigger, beside "Signed in as" (small, secondary) over the email (primary, breaks anywhere).
   - The service status as a single small line under the email: a dot and "Service online · v0.1.0", or the error text.
   - A divider below.
2. **Display (a group with a visible heading).**
   - **Units** and **Theme** are segmented controls with equal-width segments. The label sits on the left and the control on the right.
   - When the control does not fit, an em-based container query moves it under its label at full width. When it still does not fit, as at 200 % text on a phone, it becomes a vertical list of choices with a check on the selected one (Apple Weather's pattern).
   - The Theme hint stays under Theme.
   - **Backdrop** is a grid of four preview tiles, two by two. Each tile is a radio with a small rendered preview of that backdrop (the gradient, hills or waves at thumbnail size, built from the same CSS, so it is no image) and its label below. The grid falls to one column when the container is narrow.
3. **Destinations.** "Data explorer" as a full-width row at least 44 px tall, with a chevron.
4. **Sign out.** Last and apart, after a divider. A quiet text button, left-aligned, in the secondary colour, not a filled button.
5. **On phones (under 600 px).**
   - A bottom sheet: full width, top corners rounded, at most 85 dvh, scrolling inside with `overscroll-behavior: contain`.
   - A scrim: the popover's `::backdrop`, plus a scrim element in the fallback.
   - A grab handle that is a real "Close" button.
   - Outside tap, Escape and focus rules as today. The `popover=auto` light dismiss already provides the outside tap.
6. **Keyboard order** follows the visual groups. Arrow keys within each segmented or tile group are out of scope: today's controls are buttons with `aria-pressed`, and that stays.

## Decision
Graduated into ADR-0034 and Group X (Milestone 17):
- TASK-0112: the structure.
- TASK-0113: the controls that fit, and the preview tiles.
- TASK-0114: the phone sheet.

## Sources
- Apple, [Segmented controls](https://developer.apple.com/design/human-interface-guidelines/segmented-controls), Human Interface Guidelines.
- Apple, [iPhone User Guide: Weather](https://support.apple.com/guide/iphone/iph1ac0b35f/ios) (units under the location list's More menu).
- MacStories, [CARROT Weather 5.2 revamps layout customization](https://www.macstories.net/reviews/carrot-weather-5-2-revamps-layout-customization-and-adds-new-sections-and-data/).
- meteoblue, [Website darkmode is back](https://www.meteoblue.com/en/blog/article/show/39951_%E2%80%A8Website+darkmode+is+back) and its settings help.
- Windy.app, [Guide to Windy.app customization](https://windy.app/guide/guide-to-windy-app-customization.html).
- GitHub, [Profile menu enhancements in global navigation](https://github.blog/changelog/2025-09-04-profile-menu-enhancements-in-global-navigation/) (2025-09-04).
- Google, [Sign in to multiple accounts at once](https://support.google.com/accounts/answer/1721977).
- Auth0, [Light and dark themes](https://auth0.com/docs/get-started/dashboard-profile/light-and-dark-themes); Vercel Geist, [Theme Switcher](https://vercel.com/geist/theme-switcher).
- Material Design, [Sheets: bottom](https://m3.material.io/components/bottom-sheets); eBay Playbook, [Bottom sheet](https://playbook.ebay.com/design-system/components/bottom-sheet).
