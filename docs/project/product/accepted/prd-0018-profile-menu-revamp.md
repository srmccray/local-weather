---
id: '0018'
title: Profile Menu Revamp
status: Accepted
created: 2026-12-28
target_persona: Quinn
component: web
---

# PRD-0018 — Profile Menu Revamp

## Who this is for

- **Quinn**: the profile menu is the only settings surface, and it looks unfinished.
- **Wren**: wants to change units, theme or backdrop in one glance and get back to the weather.

## What the person cannot do today

Screenshots of the current menu (2026-12-28, phone and desktop, day and night) show:

- **The Backdrop row overflows.** On desktop the last option is cut off ("Minima"), and "Live sky" wraps onto two lines. The swatch dots sit above the labels, off their baseline.
- **No hierarchy.** The account email is unlabelled grey text. Units, Theme and Backdrop are three differently sized control rows. The "Service online · v0.1.0" chip floats on its own. "Data explorer" is a bare underlined link between buttons, and Sign out is a full-width button with the same weight as everything else.
- **On a phone** the panel covers the hero edge to edge, with no scrim and no sheet affordance, so it reads as a broken page rather than a menu.
- The menu has grown one row per feature (units, theme, backdrop, service, explorer) without a design pass.

## What good looks like

1. **A research spike first.** How peer apps lay out account and settings menus: Apple Weather, Carrot Weather, meteoblue, Windy, GitHub's and Google's account menus, Material 3 menus and sheets, iOS grouped lists, and movie-ranking-v2's pill toggles (screenshot shared 2026-12-28) as one reference, not a look to copy. Recommend a structure for this site, in the Tideline identity (ADR-0027).
2. **A clear layout.** An identity header (initial, email, service status), grouped settings (Display: units, theme, backdrop), destinations (Data explorer), then Sign out, quieter and last.
3. **Controls that fit.** Every segmented control fits its row at 320 px and at 200 % text with no wrapping or clipping, and the backdrop choices show a real preview swatch.
4. **A phone sheet.** A bottom or top sheet with a scrim, a grab affordance and the same focus trap, Escape and outside-click rules as today.

## What this does not do

- Add new settings. The revamp lays out what exists.
- Change how settings are stored (`localStorage`, per device).

## Checkable Outcomes

1. At 320, 412 and 1280 px, no menu control wraps, clips or overflows, in both themes (measured in Playwright).
2. axe passes with the menu open in both themes, and the keyboard order follows the visual groups.
3. Opening the menu on a phone shows a scrim, and an outside tap closes it.
4. The spike records at least six peer menus, with screenshots described in words (no copied assets).

## Linked User Stories

- [`US-0112`](../../user_stories/accepted/us-0112-find-each-setting-in-its-group.md): Find each setting in its group
- [`US-0113`](../../user_stories/accepted/us-0113-change-a-setting-without-squinting.md): Change a setting without squinting
- [`US-0114`](../../user_stories/accepted/us-0114-use-the-menu-as-a-sheet-on-my-phone.md): Use the menu as a sheet on my phone

## Slices (filed 2026-12-28 as Group X, Milestone 17)

- **[SPIKE-0111](../../backlog/complete/0111-spike-how-other-apps-lay-out-account-and-settings-menus.md): how other apps lay out account and settings menus, and a recommendation** (spike, graduated into ADR-0034): the peer survey above, with a recommended structure and a wireframe in words.
- **[TASK-0112](../../backlog/complete/0112-rebuild-the-profile-menu-in-groups.md): rebuild the profile menu in groups** (task): from the spike's recommendation.
- **[TASK-0113](../../backlog/complete/0113-fit-the-menu-controls-and-preview-the-backdrops.md): fit the menu controls and preview the backdrops** (task): no wrapping at 320 px or 200 % text, and CSS preview tiles in place of the swatch dots.
- **[TASK-0114](../../backlog/complete/0114-show-the-menu-as-a-sheet-on-phones.md): show the menu as a sheet on phones** (task): a scrim, a sheet and the existing dismissal rules.
