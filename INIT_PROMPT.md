# PROJECT: DROP ECONOMICS — Continue from here

Tasks 1–3 are DONE and tested (see README.md):
- Repo scaffold + config schema + .env handling ✓
- pipeline/factcheck.py — math verified (ratio 1:9,259,259; 200 drops) ✓
- pipeline/render_overlays.py + pipeline/assemble.py — full placeholder
  run passes end-to-end: 15.000 s master, animated counter and
  word-wrapped overlays verified frame-by-frame ✓
- Dry-run modes of generate_video.py and generate_sound.py tested ✓

## Your next tasks (in order)

### Task 4 — Live generation
- Verify the CURRENT Veo model name and Google AI python SDK call
  signature in pipeline/generate_video.py (it was written against the
  preview API and may need updating).
- Same for the ElevenLabs sound-generation endpoint in
  pipeline/generate_sound.py.
- Do NOT run --live until the user has put keys into .env and
  explicitly confirms the cost estimate from the dry-run.

### Task 5 — Blog
- Scaffold a minimal Astro (or Hugo) site in blog/ for GitHub Pages.
- One auto-generated page per episode from its config.yaml +
  factcheck output: title, the math, the prompts used, embedded video,
  captions, and a performance-notes section to fill in after posting.
- Add a script pipeline/blogpage.py that regenerates the episode page.

### Task 6 — Episode 002
- "What does it cost YOU?": a $10,000 private jet flight at €100k net
  worth = $1.16 (half a bagel). Create episodes/002-private-jet/
  config.yaml only — the pipeline must need zero code changes.

## Hard rules
- No hardcoded secrets; .env only.
- Every API call keeps its --dry-run default with cost estimate.
- Visual style stays defined once in render_overlays.py.
- After each task, run the placeholder pipeline as a regression test:
  python pipeline/render_overlays.py episodes/001-drop-counter --placeholder
  python pipeline/assemble.py episodes/001-drop-counter

Start with Task 4.
