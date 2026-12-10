# Design system

The visual language for every screen. The interactive reference is the design canvas
"Clear-to-Close Copilot — UI design direction"; this file is the source of truth for code.
Tokens live in `frontend/src/styles/tokens.css` — never hard-code a colour or size in a component.

## Principles

1. **Read like a briefing.** Lead with one plain-English sentence, then the detail.
2. **Lines for lists, tiles for summaries.** Lists use 1 px rules; the Approach overview is a
   bento grid of tiles (one hero tile with the story, small tiles with the numbers behind it).
3. **Never colour alone.** Every risk value shows a number, a word (HIGH / MEDIUM / LOW) and a colour.
4. **One obvious next step** per screen, as a labelled button.
5. **Motion explains change.** Animate only when a value changes; respect `prefers-reduced-motion`.

## Colour

Modern fintech: the Mortgage Connect maroon for the brand band and hero tile in Light mode, navy and royal blue in Midnight, royal-blue accents in both, soft blue-grey neutrals, and crimson kept
for risk only (ADR-0011). Two themes, **Light** and **Midnight** (dark), switched from the header
and remembered per browser; the first visit follows the operating system setting.

| Token | Light | Midnight | Use |
| --- | --- | --- | --- |
| `--brand-band` | Maroon `#B3201F` → `#8E1B1F` → `#6B1418` | Navy `#1E3FA8` → `#0B1F4D` → `#050C1E` | Header band behind every page |
| `--brand-hero` | Maroon gradient | Royal-blue gradient | Approach briefing tile |
| `--brand-mark` | `#8E1B1F` | `#0B1F4D` | Logo mark |
| `--accent` / `-strong` / `-tint` | `#2F5BEA` / `#2347C9` / `#E8EEFE` | `#5B82FF` / `#7D9BFF` / `#16275A` | Primary buttons, selection, focus |
| `--gold` | `#FFD27A` | same | Emphasis words on the band and hero tile |
| `--bg` | `#F4F6FA` | `#070F24` | Page background |
| `--surface` | `#FFFFFF` | `#0E1A38` | Cards, tiles, dialogs |
| `--sunk` | `#EEF1F6` | `#0A1430` | Pressed and inset states |
| `--line` / `-strong` | `#E3E8F2` / `#CBD3E1` | `#1E2C52` / `#2A3B6A` | Rules and borders |
| `--ink` / `-2` / `-3` | `#0B1B3F` / `#3E4C6B` / `#5B6B8C` | `#E8EEFF` / `#B4C1E0` / `#8FA0C6` | Text, secondary, captions |
| `--link` | `#2347C9` | `#8FAAFF` | Links |
| `--risk-high` / `-tint` / `-text` | `#D92D20` / `#FEE4E2` / `#B42318` | `#FF6B70` / `#3A1525` / `#FF9A9D` | High risk (crimson) |
| `--risk-medium` / `-tint` / `-text` | `#B26A00` / `#FCEFD6` / `#8A5200` | `#F0A050` / `#3A2A12` / `#F5BC7E` | Medium risk |
| `--risk-low` / `-tint` / `-text` | `#177A61` / `#DDF2EA` / `#11634E` | `#2CC4A8` / `#0E3330` / `#6FE0C8` | Low risk |

Blue never encodes risk, and red never decorates chrome. High risk is always labelled with a
number and a word as well as colour.

**Delay causes** each have an icon and a soft tag (`--cause-*` tokens, both themes): Title
(house), Conditions (clipboard), Taxes (building), Documents (file), On track (check).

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
