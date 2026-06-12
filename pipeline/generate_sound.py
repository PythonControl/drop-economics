"""generate_sound.py — request sound effects via ElevenLabs API.

SAFE BY DEFAULT: --dry-run unless you pass --live.

Usage:
    python pipeline/generate_sound.py episodes/001-drop-counter           # dry-run
    python pipeline/generate_sound.py episodes/001-drop-counter --live   # real calls

Requires (live mode only): ELEVENLABS_API_KEY in .env and
    pip install requests python-dotenv
Saves sounds as episodes/<ep>/assets/sound_<id>.mp3
"""
import os
import sys
from pathlib import Path

import yaml

EST_COST_PER_SFX_EUR = 0.10
API_URL = "https://api.elevenlabs.io/v1/sound-generation"  # verified 2026-06-12; returns MP3


def main() -> None:
    if len(sys.argv) < 2:
        sys.exit("Usage: python pipeline/generate_sound.py "
                 "<episode_dir> [--live]")
    ep_dir = Path(sys.argv[1])
    live = "--live" in sys.argv
    cfg = yaml.safe_load((ep_dir / "config.yaml").read_text(encoding="utf-8"))
    sounds = [s for s in cfg.get("sound", []) if s.get("prompt")]

    print(f"{'LIVE RUN' if live else 'DRY RUN (no cost)'} — "
          f"{len(sounds)} sfx, est. total "
          f"~€{len(sounds) * EST_COST_PER_SFX_EUR:.2f}\n")
    for s in sounds:
        print(f"--- {s['id']} ---\nprompt: {s['prompt']}\n"
              f"usage : {s.get('usage','')}\n")

    if not live:
        print("Dry-run complete. Re-run with --live "
              "(requires ELEVENLABS_API_KEY in .env).")
        return

    try:
        from dotenv import load_dotenv
        load_dotenv()
    except ImportError:
        pass
    key = os.getenv("ELEVENLABS_API_KEY")
    if not key:
        sys.exit("ELEVENLABS_API_KEY missing in .env")

    import requests
    for s in sounds:
        out = ep_dir / "assets" / f"sound_{s['id']}.mp3"
        if out.exists():
            print(f"{out.name} exists — skipping.")
            continue
        r = requests.post(API_URL, headers={"xi-api-key": key},
                          json={"text": s["prompt"]}, timeout=120)
        r.raise_for_status()
        out.write_bytes(r.content)
        print(f"saved -> {out.name}")

    print("\nAll sounds generated.")


if __name__ == "__main__":
    main()
