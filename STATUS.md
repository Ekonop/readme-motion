# Status

Last updated: 2026-12-29

## Real and verified

- **Spec parsing** — `.motion` DSL and JSON both produce the same model; malformed specs
  raise `SpecError` with a line number. Covered by `tests/test_spec.py`.
- **Flow rendering** — column layout, icon tiles, item pills, label chips, collision
  separation, elbow routing when a chip leaves its node's vertical span, animated dashes,
  travelling packet dots, arrowheads per `style`, dark/light palettes. Visual check done
  by rasterising with `rsvg-convert` and inspecting the frames.
- **Chart rendering** — animated `scaleX` bars with staggered delays, track, grid, value
  column, notes.
- **Embed output** — `<picture>` block with `prefers-color-scheme` sources and computed
  `width`; single-theme `<img>` variant.
- **`check`** — flags scripts/handlers/foreignObject/external URLs/missing reduced-motion
  as errors, and layout-property animation, missing a11y metadata, missing theme sibling,
  large files as warnings.
- **`init`** — scaffolds `diagrams/*.motion` and installs the skill with `--skill`.
- **Packaging** — `pyproject.toml` with console script `readme-motion`; installed in an
  isolated venv and exercised end to end.
- **Tests** — 27 stdlib `unittest` tests pass.

## Known gaps

- CSS animation inside `<img>` was verified by inspecting the emitted SVG and by
  confirming the `@keyframes` rules; it was **not** verified in a real browser on
  github.com from this environment (no headless Chrome available; `rsvg-convert` renders
  a static frame only).
- No headless-browser visual regression tests.
- Text width uses a character-width heuristic, not font metrics; very long labels can
  overflow a pill.
- Links only join adjacent columns; no general graph layout.
- Only `flow` and `chart` diagram types exist.
- No Windows/macOS-specific testing beyond stdlib portability (no platform-specific code
  is used).
