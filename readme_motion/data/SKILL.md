---
name: readme-motion
description: Create animated, theme-aware SVG diagrams for README files (architecture flows, pipelines, and benchmark bar charts) using the readme-motion CLI. Use when a README needs an animated architecture diagram, a dark/light themed SVG figure, a benchmark chart, or when asked to make a README "look like TailRemote's". Covers authoring the spec, rendering dark/light SVG pairs, validating them, and embedding them so the animation runs on GitHub.
---

# readme-motion

Animated README diagrams that are small, script-free, theme-aware SVGs with CSS-only
motion. GitHub renders them live inside `<img>`/`<picture>` because CSS keyframes are
allowed where scripts are stripped.

## When to use

- The README needs an architecture / data-flow / pipeline figure that reads as a diagram,
  not a screenshot.
- A benchmark table would land better as an animated bar chart.
- The repo should have a polished hero figure with a dark and light variant.
- Not for: charts that change on every commit (use a server-rendered chart endpoint),
  interactive demos (use a GIF/video), or logos.

## Workflow

1. **Pick the diagram type.** `flow` for systems (columns of nodes with labelled links),
   `chart` for benchmarks. One idea per diagram; split instead of cramming.
2. **Check the tool is available.**
   ```bash
   readme-motion --version || pipx run readme-motion --version \
     || python3 -m readme_motion --version   # when run from the repo checkout
   ```
   If none work, install: `pipx install git+https://github.com/Ekonop/readme-motion`.
3. **Author the spec** in `diagrams/<name>.motion` (DSL below) or `<name>.json`.
   Keep labels short (nodes ≤ 3 items, link labels ≤ 22 chars, sub ≤ 26 chars).
4. **Render both themes with the embed block:**
   ```bash
   readme-motion render diagrams/arch.motion --out docs/assets --snippet
   ```
   This writes `docs/assets/arch-dark.svg` and `arch-light.svg`, prints file sizes and a
   ready `<picture>` block sized to the real viewBox width.
5. **Validate before committing:**
   ```bash
   readme-motion check docs/assets
   ```
   Must report `0 error(s)`. Treat warnings as work to do (missing `<desc>`, layout
   properties in keyframes, missing theme pair).
6. **Paste the snippet into the README** under a short heading, inside a centred block:
   ```html
   <div align="center">
     <!-- <picture> block from step 4 -->
   </div>
   ```
7. **Verify what the user will see.** Open the SVG in a browser (or rasterise with
   `rsvg-convert -w 1100 docs/assets/arch-dark.svg -o /tmp/preview.png`) and look at it:
   no clipped text, no overlapping chips, readable contrast in both themes. Static
   rasterisers do not show motion — confirm the `<style>` block contains `@keyframes`
   and `stroke-dashoffset`/`transform`.
8. **Report** file paths, the diagram names, and that `check` passed. Never claim the
   animation looks right without opening a rendered frame.

## Flow spec (`.motion`)

```text
diagram flow
name arch                      # file stem: docs/assets/arch-dark.svg
title Edge Gateway             # <title>, printed nowhere on canvas
desc One sentence describing the diagram for alt text and screen readers.
band Private network           # optional dashed band behind the link gutter + caption
accent #38bdf8                 # one accent for icons, band border, caption
speed 1.0                      # animation speed multiplier

node browser "Any Browser" col=0 icon=browser tag="no install"
  item "HTTPS · WebSocket"     # up to 3 items; each is a pill inside the card
  item "Runs the web app"

node gateway "Edge Gateway" col=1 icon=shield tag="single node"
  item "TLS termination"

link browser gateway "Public HTTPS" sub=":443 · WebSocket" style=bi tone=signal
```

Rules:
- Inline `# comments` after a directive are allowed; quote text containing `#`
  (`title "Issue #42"`).
- `col` is 0-based and must be contiguous (`0..n`). Nodes in the same column stack
  vertically, so a `col=1` lane between two `col=0`/`col=2` nodes works as a hub.
- `link` connects **adjacent** columns only; `style` is `bi` (both arrows), `fwd`
  (arrow at destination), or `rev` (arrow at source). `tone` is `media` (green→blue),
  `signal` (blue→violet), `accent` (your accent), or `muted`.
- Multiple links between the same pair of nodes become stacked label chips and are
  separated automatically. Do not shorten labels to dodge overlap — reduce count.
- Icons: `readme-motion icons`. If a name is missing, use `box` or `server` rather than
  inventing paths.

## Chart spec (`.motion`)

```text
diagram chart
name latency
title Cold start latency
desc Comparison of cold start latency across runtimes.
unit ms
max 200                        # optional; defaults to 1.08 × the largest row
lower_better true              # optional; marks lowest (true) or highest (false) bar as "best"
row "Rust host" 11 display="11 ms" note="native, no runtime"
row "Node / Electron" 168 display="168 ms" note="bundled runtime" tone=media
```

Bars grow once on load with a staggered delay. Keep rows ≤ 6 and labels ≤ 24 chars.
Long labels are trimmed with an ellipsis and the chart widens for them automatically.

## Quality bar

- 4 px rhythm: card padding 16, item height 38, gaps 10–24 (the renderer owns these).
- One accent per diagram; link tones carry meaning, not decoration.
- Text never inside the animation path. Node title and tag are separate lines.
- Every figure ships `role="img"`, `aria-label`, `<title>`, `<desc>`, and
  `prefers-reduced-motion` — the CLI emits these; do not hand-edit them out.
- File size under 200 KB (typical output is 4–8 KB). No external fonts, images, or URLs.
- Dark and light are a pair: never commit only one variant when the README uses
  `<picture>`.

## Pitfalls

- **Snippets in Markdown code fences** do not render; paste the `<picture>` block as
  raw HTML in the README body.
- **GitHub strips `<script>`**, inline event handlers, and external references — never
  add them, and `check` will fail if you do.
- **Do not animate layout properties** (`width`, `height`, `x`, `y`); animate
  `transform`, `opacity`, or `stroke-dashoffset`.
- **Very wide diagrams** shrink to unreadable in narrow READMEs. Four columns is the
  practical maximum; if the computed width exceeds ~1200, split the figure.
- **Animated SVG degrades** to a static image in npm, VS Code preview, and some
  terminal viewers — that is expected, which is why the alt text must stand alone.
- **Don't regenerate on every build** in CI unless the spec changed; commit the SVG
  files so the README is stable and reviewable.

## Quick reference

```bash
readme-motion init --skill         # scaffold diagrams/ + install this skill
readme-motion render diagrams/arch.motion --snippet
readme-motion check docs/assets
readme-motion icons
readme-motion snippet arch --out docs/assets --width 900 --alt "..."
```
