# ADR-0013: "Liquid Depth" visual design with a 3D skyline and a force-field risk ledger

- **Status:** Accepted (supersedes the colour and layout parts of ADR-0011)
- **Date:** 2026-12-14

## Context

After the team demo the UI was judged too plain. Eight directions were explored on a design
canvas; the team chose a combination of three (Liquid Glass, 3D Risk Skyline and Depth Cards),
then picked the "force field" variant for the risk ledger. Every existing feature and both themes
had to stay, the change had to be responsive and lightweight, and no paid or third-party template
could be used.

## Decision

- **Surfaces:** frosted glass cards (`--glass*` tokens) on a slowly drifting colour mesh drawn
  by `body::before`. The earlier coloured header band is now transparent; the `--brand-*` and
  `--on-brand-*` tokens remain and point at the page inks, so every page keeps working. Light mode
  no longer uses the maroon band; indigo `#3A4CD8` is the interactive accent and crimson stays
  reserved for risk.
- **Approach:** a hero card with the headline and a floating orb for the riskiest order; four KPI
  tiles that animate in once (numbers roll in, a sheen sweeps, share bars fill); the "On approach"
  chart as an isometric **3D skyline** (plain SVG, no WebGL, tower height = risk, distance to the
  runway = days to close) with the existing flat chart one click away (choice remembered);
  "Top of the pile", the four riskiest orders as a 3D stack of cards where each card links to its
  own order and only these cards lift and tilt on hover; the triage list full width below.
- **Order page:** a glass header with a risk orb that changes colour with the what-if result, and
  the **risk ledger as a force field**: the order is an orb on a 0–100% track, each model factor is
  an arrow as long as its points, and switching on a fix retracts its arrows while the model
  re-scores the order. A readable list with the same switches sits under the picture.
- **Insights page (option E, a mix of three mockups):** the headline sits in the band with a ring
  for the late rate and four score tiles (glass in Liquid Depth, straight on the band in Mortgage
  Connect). Below it, a dark **workbench** with five tabs (Pipeline, Causes, Regions, Model, Team,
  kept in the URL as `?tab=`): each tab shows one chart as front-facing 3D bars that start from zero,
  glowing rings for causes and model scores, a readout that names the bar under the pointer or
  keyboard focus, and three "Key takeaways" worked out from the live figures. The processor table
  stays one click away under the Team chart.
- **Motion:** entrance animations and gentle idle motion only; no cursor-driven movement except on
  the "Top of the pile" cards. Everything respects `prefers-reduced-motion`, and hover effects only
  apply to devices with a fine pointer.
- **Two colour palettes, both kept:** a swatch button in the header switches between Liquid Depth
  (indigo on a colour mesh, the default) and Mortgage Connect (the original ADR-0011 colours: maroon
  band in Light, navy band in Midnight, royal-blue actions). It is independent of the light /
  Midnight switch, set on `<html data-palette>` before first paint and remembered per browser.
- **No new dependencies.** Fonts, icons and libraries are the ones already in the project.

## Consequences

- The dark "instrument" panels (skyline, ledger) stay dark in both themes by design.
- `backdrop-filter` is used on cards; browsers without it still get a readable translucent card.
- Header and band colours go through `--chrome-*` and `--band-*` tokens so each palette can paint
  them; page code never checks which palette is active.
