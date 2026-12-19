# Design brief — AI Tech Compliance / Evidence Check

Written from 30+ screenshots of 2026 AI SaaS sites and our own site (paths at the end).
Mood: dark plum, rose accent, editorial serif display. Restrained, not neon.

## 1. Why ours looks AI-made (what is visibly wrong, and the fix)

1. **Gradient text on the H1** ("This one stops the answers you can't prove." coral→pink→orchid). The single loudest template tell. Fix: solid `--text-1`, and mute the second line to `--text-2` instead (Linear, Mintlify).
2. **Gradient + glow on everything.** Gradient CTA, gradient card borders, 3 radial blobs, `box-shadow: 0 12px 32px rgba(224,69,123,.85)` under every pink button. Fix: solid rose CTA, no colored shadow, at most one soft neutral light behind the hero.
3. **Every surface is the same glass card** (`#3a1a2c` at 72% + blur 18px, radius 20px) on the same plum. No depth hierarchy. Fix: 3 flat bg layers, 1px hairlines, cards only where content is truly a card; radius 12px.
4. **Every section has identical rhythm:** left H2 + 2-line muted lede + 3–4 equal cards, repeated 5 times, same padding. Fix: alternate layouts (split 5/7, full-bleed product crop, flat table, single statement, closing band).
5. **Too many pills and chips:** verdict pills with icon, `T1–T16` tags, "Only dataset in this demo", "Solo founders / Small SaaS teams", `ANSWER/REVIEW/CANNOT_CLAIM` code chips, filter pills, progress pill. Fix: pill = status only; verdict = 8px dot + word; drop trap tags from rows (move to detail).
6. **Icon tile in every card and list item** (doc, quotes, `<>`, user, check-circle, triangle, x-circle, rocket, zap). It reads as an icon library, not a product. Fix: numerals `01–04` only; max 3 icons per screen.
7. **Tiny icon-bullets under the hero CTA** ("Every quote verified…", "16-question…", "Drafted by a Fireworks model…"). Fix: one 12px mono line, or delete — the product shot should prove it.
8. **Type is hazy and flat.** Barlow (DIN-ish) at 700 for a 72px H1, body in mauve `#dcc3cf` on plum (pink-on-pink, low contrast), mono uppercase scattered everywhere. No editorial voice. Fix: serif display + neutral off-white text ramp; mono only for ≤4-word labels and data.
9. **7 competing hues.** Brand rose `#e0457b`, pink, orchid, coral + green/amber/red verdicts — and "Can't claim" `#ff7a8e` is almost the brand rose. Fix: 1 brand accent + 3 verdict colors kept inside data surfaces; "Can't claim" moves to a true brick red.
10. **Fake product shot with truncated text** ("Do you red-team the Insights Assistant (ad…", "No document in the corpus addresses adversarial …"). Real sites show the real UI uncut (Linear, Clerk, Mintlify). Fix: one real crop — question, verdict, draft, highlighted quote, code checks.
11. **Big benchmark numbers in gradient text** and 4 identical stat cards. Fix: solid `tabular-nums`, one hero stat + a comparison row.

## 2. What the best sites do (pattern → who shows it)

1. **Editorial serif display + clean sans body.** Fireworks.ai ("Your first step towards owning your intelligence", ~56px serif, centered on cream), Vanta ("Get your compliance together", serif on lilac), Harvey ("Build a Frontier Legal Organization", ~64px serif left, body right), Resend ("Email for developers", ~88px serif white on black).
2. **Or one grotesque, few weights, tight tracking.** Linear: 48px / 500 / -0.02em, left, `#f7f8f8` on `#08090a`. Clerk: 64px / 700 / -0.03em centered. Attio: 72px / 500 centered. Framer: 56px / 500 left.
3. **One accent, used once.** Vanta purple appears in the hero band + CTA only. Clerk is pure white with a single purple dot. Linear is monochrome. Resend is black/white + red logo.
4. **Two-tone headline device.** Linear "Build on a shared foundation." (white) / "Structured context for your software factory." (gray). Mintlify does the same. One idea, two lines, no gradient.
5. **Whitespace + hairlines instead of card grids.** 96–160px between sections, 1px rules, flat backgrounds. Cards only for genuinely separate objects.
6. **Real product UI as the hero visual.** Linear's app window with a floating composer, cropped and faded at the bottom. Clerk's real sign-in widget in a browser frame with blurred surroundings. Attio's window with mac dots. Raycast's launcher with a halo from the app itself.
7. **Product shots bleed off the edge** (Mintlify's docs window runs off right and bottom) to imply "more inside".
8. **Mono uppercase micro-labels, 11–12px, +0.1em** — Fireworks eyebrow "THE SPECIALIZED INTELLIGENCE PLATFORM", Linear "POWERING MORE THAN 50,000 COMPANIES", Mintlify's live strip ("API requests 21,199" in mono).
9. **Quiet social proof.** Linear/Vanta: grayscale logos at ~22px height, no boxes, one mono caption. Clerk: 2×2 grid of `100,000+` (28px / 600) over a 12px gray label. No stars, no fake quotes.
10. **Borders and radii are small and consistent.** 1px `rgba(255,255,255,.07)` on dark, `#e6e6e6` on light. Radius 8–12px for cards and buttons, 16px for a product frame; full pills only for the nav CTA / status.
11. **Shadows are almost absent on dark.** Depth = border + one lighter surface (Linear `#141516` on `#08090a`). Light sites use one large soft ambient shadow under the product frame. No glow on buttons.
12. **Motion is small and purposeful.** Reveal = 12–16px rise + fade, 400–500ms, ease-out, 50ms stagger, once. Hover = border brighten + 1px lift, 120–150ms. One ambient motion max (Raycast's halo, Framer's agent typing = demoing the product).
13. **Nav:** 64px, logo left, 4–6 links at 14px muted, right = text "Log in" + one solid button. Raycast/Clerk float it as a bordered pill bar with a faint shadow.
14. **CTA hierarchy:** one solid high-contrast primary + one ghost/text secondary. Fireworks: plum pill "Start with Nexus →" + text link "Explore the platform →".
15. **Quiet footer:** hairline top, 13px muted links; Anthropic's is a black band with the wordmark; never a card.

## 3. Our design spec

### Color tokens (dark plum, restrained)
```
--bg-0: #0F070C   page base          --text-1: #F7F1F3   primary (neutral warm white)
--bg-1: #160C12   alternate band     --text-2: #B9A9B1   secondary
--bg-2: #1E1219   raised: cards/panel --text-3: #85727D  labels, captions
--bg-3: #2A1A24   hover / selected   --bg-inset: #0B0509 code, quote wells
--line: #2A1B24   hairline           --line-strong: #3D2A36
--accent: #E0457B  hover #EE5A8C  pressed #C7376A  tint #2A121C  on-dark text #FF8CB0
--ok: #3DD68C   --ok-tint: #12261F   --ok-text: #6EE7B7     Supported
--warn: #F5B544 --warn-tint: #2A2012 --warn-text: #FCD34D   Needs review
--stop: #E5484D --stop-tint: #2C1417 --stop-text: #FF7B7F   Can't claim (true red, not pink)
```
Rules: accent appears once per viewport (primary CTA, focus ring, active tab, quote highlight). Verdict colors live only on the dot, the label word, and a 2px row bar — never on card fills, borders, or numbers. Text is neutral, never pink-tinted.

### Type (self-hosted, woff2, latin subset, preload 2 files)
| Role | Font | Desktop | Mobile | Weight / tracking / leading |
|---|---|---|---|---|
| Display H1 | Instrument Serif | 72px | 44px | 400 / -0.005em / 1.02 |
| Section H2 | Instrument Serif | 42px | 32px | 400 / 0 / 1.08 |
| H3 | Inter | 19px | 18px | 600 / -0.01em / 1.3 |
| Lede | Inter | 18px | 16px | 400 / 0 / 1.55, max 58ch, `--text-2` |
| Body / UI | Inter | 15px | 15px | 400 / 0 / 1.6 |
| Small | Inter | 13px | 13px | 400 / 0 / 1.5, `--text-3` |
| Label | Geist Mono | 12px | 11px | 500 / 0.1em / uppercase, `--text-3` |
| Data / code | Geist Mono | 13px | 12px | 400 / 0 / 1.55, `font-variant-numeric: tabular-nums` |
| Stat number | Inter | 56px (hero) / 32px | 40 / 28 | 600 / -0.03em / 1, tabular-nums |

Fonts, all SIL OFL 1.1 (free to bundle, keep the `OFL.txt` beside them):
- **Instrument Serif** — https://github.com/Instrument/instrument-serif (mirror: https://github.com/google/fonts/tree/main/ofl/instrumentserif)
- **Inter** (v4.1) — https://github.com/rsms/inter/releases
- **Geist Mono** (v1.10.0, repo `vercel/geist-font`) — https://github.com/vercel/geist-font/releases
- Fallback if one sans only: Geist for everything, same repo.

### Scale, grid, radii, shadow
- Spacing: 4, 8, 12, 16, 24, 32, 48, 64, 96, 128. Section padding 128px desktop / 72px mobile. Container 1120px, 12 columns, 24px gutter.
- Radii: 6px inputs/chips, 8px buttons, 12px cards, 16px product frame. No 20px.
- Shadow: dark = none, except `inset 0 1px 0 rgba(255,255,255,.04)` on raised surfaces and `0 24px 60px -24px rgba(0,0,0,.7)` under the product frame. Focus: `0 0 0 3px rgba(224,69,123,.35)`.
- Buttons: height 40px (primary) / 36px (sm), padding 0 18px, 14px Inter 500, radius 8px. Primary = solid `--accent` + `--text-1`; secondary = 1px `--line-strong`, transparent bg, `--text-1`.

### Landing page, section by section
1. **Nav (64px, sticky, `--bg-0` at 90% + hairline bottom).** Left: 20px solid rose mark + "Evidence Check" 15px/600. Center: How it works · Benchmark · Who it's for · Harness vs model (14px, `--text-2`). Right: "Open demo" text link + primary "Try the demo".
2. **Hero (left 7/12, right 5/12; top padding 96px).** Label `EVIDENCE-GATED QUESTIONNAIRES`. Serif H1, two lines: line 1 `--text-1`, line 2 `--text-2` ("Other tools help you answer faster." / "This one stops what you can't prove."). Lede 2 sentences. Primary "Try the demo →" + ghost "See the benchmark". One mono line: `16 questions · 10 traps · Kestrel Cloud demo`. Right: **real product crop** — one question expanded: question text (full, not truncated), verdict dot + word, draft answer, verbatim quote in a `--bg-inset` well with the matching sentence highlighted in accent tint, and three code checks (`✓ quote found · ✓ scope matches · ✓ no conflict`) in mono. Frame: 1px `--line-strong`, radius 16, ambient shadow, bottom edge fading into `--bg-0`.
3. **Proof strip (hairline top/bottom, 3 columns, no cards).** `0 vs 5` dangerous errors · `95.8%` traps flagged · `16/16` quotes verified word-for-word. 32px numbers over 12px mono labels.
4. **The three verdicts (flat 3 columns, vertical hairlines).** Dot + name + one sentence + "what happens next" in `--text-3`. No icons, no code chips, no card fills.
5. **How it works (numbered timeline, flat).** `01 02 03 04` in 32px serif numerals above a 1px connector; one H3 + two lines each. Step 04 carries a small real crop of the review drawer. No icon tiles.
6. **Benchmark (full-bleed `--bg-1` band).** Label `BENCHMARK · 3 RUNS · DEV / HOLDOUT`. Serif H2. Left: hero stat `0` vs `5` (tabular) with one caption. Right: 4 metric rows as thin horizontal bars (harness vs model-alone), value in mono, label 13px. Caveat as a 12px `--text-3` footnote, not a dashed box. No gradient numbers, no 4 equal cards.
7. **What the harness catches (2-column diff rows, 3 examples, hairlines).** Left "Model alone" — struck-through false claim in `--stop-text`. Right "With Evidence Check" — verdict dot + word, then the contradicting sentence quoted from the doc with its source. Stacked on mobile.
8. **Who it's for (split 5/7).** Left: serif H2 + short paragraph. Right: two blocks, each with a hairline top, H3, paragraph — no pills, no checkmark lists.
9. **Closing band (`--bg-1`, centered, 128px padding).** Serif line 40px, one solid rose button, mono caption `No sign-up · recorded run`. No gradient panel, no border.
10. **Footer (hairline top, 13px `--text-3`).** Left: "Built at the Fireworks Ultra-fast Buildathon with Nexus. Demo data is fictional." Right: 3 links.

### App layout (app.html)
- **Top bar 56px:** mark + wordmark; tabs **left-aligned** as underline tabs (Start · Results · Gaps), 2px accent underline on active; right: plain mono `0 / 16 reviewed` with a 2px progress line under it, and ghost "Export CSV". Kill the centered pill toggle and the progress pill.
- **Page header:** 32px serif H1 + 13px mono meta line.
- **Summary:** 3 flat tiles on `--bg-2`, 1px `--line`, radius 12. Dot + label, 32px tabular number, 12px caption. Selected = `--line-strong` + `--bg-3`. No left color bars, no glow, no icon tiles.
- **Filters:** underline text tabs (`All 16` / `Needs attention 11`), count on the right.
- **Table:** flat on `--bg-0`; header 11px mono uppercase `--text-3` on `--bg-1`; rows separated by 1px `--line`; hover `--bg-1`; selected `--bg-2` + 2px verdict bar at the left edge (the only color in the row). Verdict = dot + word, no pill. Remove `T1–T16` badges from rows.
- **Detail drawer:** 480px right drawer on `--bg-2`, 1px left border. Verdict, Draft answer, Quote check (highlighted quote), Rules fired (mono ✓/✗ list), Who to ask. Esc closes.
- **Start view:** single column max 640px; numbered labels `01 Dataset`, `02 Who is asking?` in mono; one card; the 4 steps become a flat hairline list with `Waiting` in `--text-3` (not pills).

### Motion
- Tokens: `--dur-1: 120ms` (hover), `--dur-2: 200ms` (tabs, drawer), `--dur-3: 480ms` (reveal); `--ease: cubic-bezier(.2,.7,.2,1)`.
- Reveal: opacity 0→1 + `translateY(12px→0)`, once, 50ms stagger, threshold 0.15. Hover: border-color + bg, optional `translateY(-1px)`. Drawer: 200ms slide + fade, scrim fades. Verdict/filter change: 180ms color crossfade.
- Animate only `transform` and `opacity`. One ambient motion max on the page (e.g. the hero quote highlight fades in once on load).
- `@media (prefers-reduced-motion: reduce)`: no transforms, no stagger, opacity-only or instant, transitions `0.01ms`.

### Don't do
- No gradient text, no multi-stop gradients on buttons, cards, borders, or numbers.
- No colored glow shadows, no radial blobs behind sections, no `backdrop-filter` glass on content cards.
- No second accent hue (no orchid/coral/purple); accent once per viewport.
- No 20px radius everywhere; no pill for non-status things; no icon tile per card; no icon + pill + code chip stack.
- No emoji, sparkles, rockets, "AI" glow.
- No truncated text inside product shots; no fake logos or testimonials — real benchmark numbers only.
- No identical 3-card grid twice in a row; don't center everything (center only the closing band and single statements).
- No uppercase body copy; mono uppercase for ≤4 words only.

## Screenshots

All under `/tmp/claude-1000/-home-julian-VS-Code-work-space-Fireworks-Buildathon/428f8393-9ddc-42c6-acaf-126df4e9de6f/scratchpad/refs/`

Ours: `ours-index-hero.png`, `ours-index-mid.png`, `ours-index-full.png`, `ours-index-lower1.png`, `ours-index-lower2.png`, `ours-app-results.png`, `ours-app-queue.png`
References (hero 1440x900 / mid 1440x2600): `linear-hero.png` `linear-mid.png`, `vercel-hero.png` `vercel-mid.png`, `resend-hero.png` `resend-mid.png`, `raycast-hero.png` `raycast-mid.png`, `cursor-hero.png` `cursor-mid.png` (now redirects to Grok Build), `fireworks-hero.png` `fireworks-mid.png`, `anthropic-hero.png` `anthropic-mid.png`, `clerk-hero.png` `clerk-mid.png`, `mintlify-hero.png` `mintlify-mid.png`, `harvey-hero.png`, `hebbia-hero.png` `hebbia-mid.png`, `sierra-hero.png` `sierra-mid.png`, `vanta-hero.png` `vanta-mid.png`, `attio-hero.png` `attio-mid.png`, `framer-hero.png` `framer-mid.png`, `v0-hero.png` `v0-mid.png`.
Skipped: drata.com (Cloudflare bot check), harvey-mid (timed out), hebbia-mid (lazy sections blank), cursor (redirected).
