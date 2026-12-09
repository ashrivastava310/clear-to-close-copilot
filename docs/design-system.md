# Design system

The visual language for every screen. The interactive reference is the design canvas
"Clear-to-Close Copilot — UI design direction"; this file is the source of truth for code.
Tokens live in `frontend/src/styles/tokens.css` — never hard-code a colour or size in a component.

## Principles

1. **Read like a briefing.** Lead with one plain-English sentence, then the detail.
2. **Lines, not boxes.** Lists use 1 px rules. Panels are reserved for drafts, overlays and the radar.
3. **Never colour alone.** Every risk value shows a number, a word (HIGH / MEDIUM / LOW) and a colour.
4. **One obvious next step** per screen, as a labelled button.
5. **Motion explains change.** Animate only when a value changes; respect `prefers-reduced-motion`.

## Colour

Inspired by the account's crimson, white and charcoal palette. The client's logo and name are
not used (DATA_POLICY.md).

| Token | Hex | Use |
| --- | --- | --- |
| `--brand-900` | `#6B1418` | Brand band gradient edge |
| `--brand-800` | `#8E1B1F` | Brand band, logo mark |
| `--brand-600` | `#A4161A` | Primary buttons |
| `--brand-500` | `#B3201F` | Brand band highlight |
| `--brand-rose` | `#F4B4B0` | Illustration lines on the band |
| `--gold` | `#FFD27A` | Emphasis words on the band |
| `--bg` | `#F6F6F7` | Page background (Mist) |
| `--surface` | `#FFFFFF` | Panels, rows on hover |
| `--sunk` | `#EFF0F2` | Code, traces, pressed states |
| `--line` | `#E3E5E8` | Rules and borders |
| `--ink` | `#1F2328` | Text (Charcoal) |
| `--ink-2` | `#4B5563` | Secondary text (Slate) |
| `--ink-3` | `#667085` | Captions, axis labels |
| `--link` | `#3E5C76` | Links, focus ring (Steel) |
| `--risk-high` / `-tint` / `-text` | `#D92D20` / `#FEE4E2` / `#B42318` | High risk |
| `--risk-medium` / `-tint` / `-text` | `#B26A00` / `#FCEFD6` / `#8A5200` | Medium risk |
| `--risk-low` / `-tint` / `-text` | `#177A61` / `#DDF2EA` / `#11634E` | Low risk |

Crimson is brand only (band, logo, primary button) and never encodes data. High risk is a
brighter red and is always labelled.

**Delay causes** each have an icon and a soft tag: Title (house, `#2E4A63` on `#E4ECF3`),
Conditions (clipboard, `#0F6A80` on `#DDF1F5`), Taxes (building, `#6A47B8` on `#EEE8FA`),
Documents (file, `#4B5563` on `#EFF0F2`), On track (check, low-risk colours).

## Type

| Role | Font | Weight / size |
| --- | --- | --- |
| Headlines, big numbers | Plus Jakarta Sans | 700–800 · 20–44 px · tracking −0.03em |
| Interface, body | Geist | 400 / 500 / 600 · 13–16 px |
| IDs, figures, dates, traces | Geist Mono | 400 / 600 · 11–18 px, tabular |

All fonts are SIL Open Font License and self-hosted from npm packages (no CDN at runtime).

## Layout and shape

- Max content width 1360 px, page gutter 40 px (20 px on phones).
- Spacing scale (px): 4, 8, 12, 16, 24, 32, 48.
- Radius: 4 px tags, 8 px controls, 10–14 px panels, 999 px pills.
- One shadow, overlays only: `0 30px 80px rgba(31,35,40,.35)`.
- Touch targets ≥ 44 px. Text contrast ≥ 4.5:1.

## Components

| Component | Notes |
| --- | --- |
| `BrandBand` | Crimson gradient band with header, briefing headline, three headline figures, one CTA, faint house line art |
| `RiskBadge` | Mono word on tint (HIGH / MEDIUM / LOW) |
| `RiskValue` | Mono percentage in risk colour + 3-segment meter |
| `CauseTag` | Icon + label pill per delay cause |
| `ApproachRadar` | Orders plotted by days to close (x) and delay probability (y), tier bands, closing-day line with key icon |
| `TriageRow` | Grid row separated by rules; whole row is a link; nudges 4 px on hover |
| `RiskLedger` | Waterfall from the portfolio average to the score; switches for “assume resolved”; animated bars |
| `StatusRail` | Vertical timeline; stalled step highlighted in high-risk tint |
| `CopilotPalette` | Ctrl/⌘K command dialog; answers cite order IDs; collapsible tool trace |
| `Button` | Primary (crimson), secondary (white, line border), ghost (steel text) |

## Motion

| Interaction | Animation |
| --- | --- |
| Ledger switch | Bars and score retween 350 ms, `cubic-bezier(.2,.8,.2,1)` |
| Row hover | Background fade 160 ms, arrow nudge 4 px |
| Overlay open | Fade + rise 8 px, 200 ms |
| Radar dot hover | Scale 1.35, 200 ms |

Nothing loops or autoplays. With `prefers-reduced-motion: reduce` all durations become 0.

## Libraries (all free)

| Library | Licence | Use |
| --- | --- | --- |
| Radix UI primitives | MIT | Dialog, Switch, Tooltip, Tabs |
| cmdk | MIT | Copilot command palette |
| Motion | MIT | Ledger and score animation |
| lucide-react | ISC | Icons |
| @fontsource-variable/plus-jakarta-sans, geist | OFL | Self-hosted fonts |
