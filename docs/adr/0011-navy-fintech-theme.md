# ADR-0011: Navy and royal-blue fintech theme with a Midnight dark mode

- **Status:** Accepted (supersedes the colour part of ADR-0008)
- **Date:** 2026-12-09

## Context

The first design used a crimson brand inspired by the account's website. The team wanted the
product to read as a modern fintech tool rather than a corporate banking portal, with light and
dark themes, while keeping the existing React + CSS Modules stack and using free resources only.
Five directions were compared (minimal fintech, bento grid, midnight premium, glass accent,
data-dense insights) against free, licence-checked references: shadcn/ui-based templates (MIT),
Tremor components (Apache-2.0) and Magic UI (MIT).

## Decision

- **Brand:** in Light mode the header band and the hero tile use the Mortgage Connect maroon
  (`#8E1B1F` family, colours only, no logo or name); in Midnight they use navy `#0B1F4D` and royal
  blue `#2F5BEA`. Buttons, links and selection use royal blue in both. Soft blue-grey neutrals,
  gold for emphasis.
- **Brighter crimson is reserved for risk** and is always labelled with a number and a word, so
  it stays distinct from the maroon band. Blue never encodes data.
- **Minimal fintech base** for every page; **bento grid** for the Approach overview (hero story
  tile, KPI tiles, a clickable risk-mix bar that filters triage, an Ask-the-Copilot tile).
- **Midnight dark mode** via `<html data-theme="dark">`, toggled in the header, remembered in
  localStorage and defaulting to the OS setting; a small inline script applies it before first
  paint so there is no flash.
- **No new UI dependencies.** The design language is rebuilt in our own components and tokens;
  no template code is copied, so no third-party licence obligations apply. Glassmorphism is not
  used on data surfaces (readability); Tremor templates are reference only because their README
  states a separate Tremor License.

## Consequences

- All colours come from `tokens.css`; a theme is a token override, not component changes.
- Components must not hard-code colours (the few fixed whites sit on the always-dark brand band).
- The design canvas artifact still shows the crimson exploration and is historical.
