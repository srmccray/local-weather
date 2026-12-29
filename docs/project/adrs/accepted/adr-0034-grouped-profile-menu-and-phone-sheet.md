# ADR-0034: Grouped Profile Menu and Phone Sheet

## Status
Accepted

## Date
2026-12-28

## Context
The profile menu (TASK-0061) is the site's only settings surface. It grew one row per feature, and every control group overflows somewhere ([SPIKE-0111](../../backlog/complete/0111-spike-how-other-apps-lay-out-account-and-settings-menus.md)):
- Backdrop overflows by 14–16 px at 100 % text on a phone and on desktop, and by up to 328 px at 200 %.
- Theme overflows by up to 123 px at 200 %.
- "Live sky" wraps at every width.
- On a phone the panel can be taller than the screen and cannot scroll.

## Decision
1. **Four groups, in order.** An identity header (initial, "Signed in as", email, service status), then Display (Units, Theme, Backdrop), then destinations (Data explorer), then Sign out. Dividers separate them, and DOM order matches visual order.
2. **Controls reflow; they never wrap or clip.**
   - Segmented controls have equal-width segments and labels that do not wrap.
   - An em-based container query on each row moves the control under its label at full width, then turns it into a vertical choice list with a check mark. Because the queries are in em, they follow the text size.
   - Controls stay buttons with `aria-pressed`, as today.
3. **Backdrop preview tiles.**
   - Four tiles, two by two, falling to one column. Each tile shows a thumbnail of its backdrop drawn with the same CSS tokens (no images, no new dependency, ADR-0016), with its label below.
   - The tile previews are static, so reduced motion needs nothing extra.
4. **A phone sheet under 600 px.**
   - A bottom sheet, at most 85 dvh, scrolling inside with `overscroll-behavior: contain`.
   - A visible scrim: the popover's `::backdrop`, or a scrim element in the fallback. Tapping it closes the sheet.
   - The grab handle is a real "Close" button, so the affordance is never inert.
   - Escape, outside tap and focus return work as today.
5. **Sign out is quiet.** A secondary-coloured text button, left-aligned, last.
6. **Identity (ADR-0027).** Tideline tokens only. The pill shape echoes movie-ranking-v2's toggles, but nothing else is copied.

## Consequences
- **No overflow anywhere.** At 320, 412 and 1280 px, in both themes and at 200 % text, no control wraps, clips or overflows. A Playwright measurement guards it.
- **The panel is taller.** The preview tiles add height on desktop. The sheet's internal scroll covers phones.
- **No settings change.** No new settings, and storage is unchanged: `localStorage`, per device.
