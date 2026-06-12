# DROP ECONOMICS — AI Video Pipeline

Viral short-form videos (TikTok/Reels/Shorts) visualizing billionaire
spending at normal-person scale. Episode 001: Elon Musk's $200 Dom
Pérignon = 200 drops of tap water for someone with €100k net worth.

## Status

- [x] Task 1 — Repo scaffold, config schema, .env handling
- [x] Task 2 — factcheck.py (math verified: 1 : 9,259,259 / 200 drops)
- [x] Task 3 — render_overlays.py + assemble.py, full placeholder run
      passes end-to-end (15.000 s master, counter + overlays verified)
- [ ] Task 4 — live API generation (dry-run implemented & tested;
      live mode needs API keys, see below)
- [ ] Task 5 — blog scaffold (Astro/Hugo on GitHub Pages)
- [ ] Task 6 — episode 002 as a single new config.yaml

## Quick start

```bash
pip install pyyaml                       # ffmpeg must be installed
python pipeline/factcheck.py episodes/001-drop-counter/config.yaml
python pipeline/render_overlays.py episodes/001-drop-counter --placeholder
python pipeline/assemble.py episodes/001-drop-counter
```

Output lands in `episodes/001-drop-counter/output/` — three platform
exports, captions.txt and loop-check frames.

## Going live (real AI clips)

1. Copy `.env.example` to `.env`, add your keys
   (Google AI Studio for Veo, ElevenLabs for sound).
2. `pip install google-genai requests python-dotenv`
3. Always dry-run first (prints prompts + cost estimate):
   ```bash
   python pipeline/generate_video.py episodes/001-drop-counter
   python pipeline/generate_sound.py episodes/001-drop-counter
   ```
4. Then add `--live` to generate for real (~€2–3 per clip; verify the
   current Veo model name in generate_video.py before the first run).
5. Re-render WITHOUT `--placeholder`, then assemble:
   ```bash
   python pipeline/render_overlays.py episodes/001-drop-counter
   python pipeline/assemble.py episodes/001-drop-counter
   ```

## Adding a new episode

Copy `episodes/001-drop-counter/config.yaml` to
`episodes/002-<slug>/config.yaml`, change the math inputs, shots and
captions — the pipeline does the rest. Visual style (font, counter,
colors) lives once in `pipeline/render_overlays.py`.

## Principles

- No hardcoded secrets — `.env` only
- Every API call supports dry-run with cost estimate
- All math reproducible from config.yaml (factcheck.py)
- Identical visual style across all episodes
