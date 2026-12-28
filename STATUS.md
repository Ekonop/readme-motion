# Status

Last updated: 2026-12-29

## Real and verified

- **Spec parsing** — `.motion` DSL and JSON both produce the same model; malformed specs
  raise `SpecError` with a line number. Inline `# comments` are stripped outside quotes
  and without eating `#rrggbb` accent values or `C#`. Covered by `tests/test_spec.py`.
- **Flow rendering** — column layout, icon tiles, item pills, label chips, collision
  separation, elbow routing when a chip leaves its node's vertical span, animated dashes,
  travelling packet dots (straight segments > 16 px), arrowheads per `style`, dark/light
  palettes, deterministic ellipsis trimming for titles, tags, items, chip labels, band
  captions and footers. Visual check done by rasterising with `rsvg-convert`.
- **Chart rendering** — animated `scaleX` bars with staggered delays, track, grid, value
  column, notes; dynamic left gutter with ellipsis fit and automatic width growth;
  `lower_better true|false` marks the lowest/highest bar as `best`; `speed` scales grow
  duration and stagger.
- **Embed output** — `<picture>` block with `prefers-color-scheme` sources and computed
  `width`; single-theme `<img>` variant.
- **`check`** — flags scripts/handlers/foreignObject/external URLs/missing reduced-motion
  as errors, and layout-property animation, missing a11y metadata, missing theme sibling,
  estimated text overflow past the canvas (heuristic), large files as warnings.
- **`init`** — scaffolds `diagrams/*.motion` and installs the skill with `--skill`.
- **Packaging** — `pyproject.toml` with console script `readme-motion`; installed in an
  isolated venv and exercised end to end.
- **CLI** — covered by `tests/test_cli.py` (init, init --skill, render --json, check
  --json, snippet, icons, error exit codes).
- **Tests** — 50 stdlib `unittest` tests pass.

## Known gaps

- CSS animation inside `<img>` was verified by inspecting the emitted SVG and by
  confirming the `@keyframes` rules (and GitHub's raw SVG CSP allows inline styles); it
  was **not** verified in a real browser on github.com from this environment (no headless
  Chrome/Playwright; `rsvg-convert` renders a static frame only, Firefox is installed but
  no driver is wired up).
- No headless-browser visual regression tests.
- Text width uses a character-width heuristic, not font metrics; labels are trimmed to
  fit their boxes and `check` warns on canvas overflow, but the estimate can differ from
  real font metrics.
- Links only join adjacent columns; no general graph layout.
- Only `flow` and `chart` diagram types exist.
- No Windows/macOS-specific testing beyond stdlib portability (no platform-specific code
  is used).
