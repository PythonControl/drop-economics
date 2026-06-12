"""generate_video.py — generate AI video shots via Replicate (Kling v3).

SAFE BY DEFAULT: runs in --dry-run mode unless you pass --live.
Dry-run prints every prompt + a cost estimate and makes NO api calls.

Usage:
    python pipeline/generate_video.py episodes/001-drop-counter            # dry-run
    python pipeline/generate_video.py episodes/001-drop-counter --live    # real calls
    python pipeline/generate_video.py episodes/001-drop-counter --live --pro  # 1080p

Requires (live mode only): REPLICATE_API_TOKEN in .env and
    pip install replicate python-dotenv requests
Saves clips as episodes/<ep>/assets/shot_N.mp4

Pricing (Kling v3 on Replicate, approx):
  Standard (720p): ~$0.28/run
  Pro (1080p):     ~$0.55/run
Each shot is generated at its natural duration (capped to 5s min, 15s max).
"""
import os
import sys
from pathlib import Path

import yaml

MODEL = "kwaivgi/kling-v3-video"
PRICE_STANDARD = 0.28
PRICE_PRO = 0.55
MIN_DUR = 5     # Kling minimum duration
MAX_DUR = 15


def load_env() -> None:
    try:
        from dotenv import load_dotenv
        load_dotenv()
    except ImportError:
        pass


def clamp_dur(dur: float) -> int:
    """Kling requires integer seconds, 5–15."""
    return max(MIN_DUR, min(MAX_DUR, round(dur)))


def main() -> None:
    if len(sys.argv) < 2:
        sys.exit("Usage: python pipeline/generate_video.py <episode_dir> [--live] [--pro]")

    ep_dir = Path(sys.argv[1])
    live = "--live" in sys.argv
    pro = "--pro" in sys.argv
    mode = "pro" if pro else "standard"
    price = PRICE_PRO if pro else PRICE_STANDARD

    cfg = yaml.safe_load((ep_dir / "config.yaml").read_text(encoding="utf-8"))
    shots = cfg["shots"]
    total_cost = len(shots) * price

    print(f"{'LIVE RUN' if live else 'DRY RUN (no cost)'} — "
          f"{len(shots)} shots ({mode}), est. total ~${total_cost:.2f}\n")

    for shot in shots:
        dur = float(shot["end"]) - float(shot["start"])
        gen_dur = clamp_dur(dur)
        print(f"--- Shot {shot['id']} (target {dur:.1f}s → generate {gen_dur}s) ---")
        print(shot["prompt"].strip(), "\n")

    if not live:
        print(f"Dry-run complete. Re-run with --live (requires REPLICATE_API_TOKEN in .env).")
        return

    load_env()
    token = os.getenv("REPLICATE_API_TOKEN")
    if not token:
        sys.exit("REPLICATE_API_TOKEN missing in .env")
    os.environ["REPLICATE_API_TOKEN"] = token

    try:
        import replicate
    except ImportError:
        sys.exit("Install SDK first: pip install replicate")

    import requests

    (ep_dir / "assets").mkdir(exist_ok=True)

    for shot in shots:
        dur = float(shot["end"]) - float(shot["start"])
        gen_dur = clamp_dur(dur)
        out = ep_dir / "assets" / f"shot_{shot['id']}.mp4"
        if out.exists():
            print(f"shot_{shot['id']}.mp4 exists — skipping.")
            continue

        print(f"Generating shot {shot['id']} ({gen_dur}s, {mode}) ...")
        output = replicate.run(
            MODEL,
            input={
                "prompt": shot["prompt"].strip(),
                "duration": gen_dur,
                "aspect_ratio": "9:16",
                "mode": mode,
                "generate_audio": False,
            },
        )

        # output is a URL string or FileOutput object
        url = str(output) if not hasattr(output, "url") else output.url
        print(f"  downloading {url[:70]}...")
        r = requests.get(url, stream=True, timeout=300)
        r.raise_for_status()
        out.write_bytes(r.content)
        print(f"  saved -> {out.name}")

    print("\nAll shots generated. Next: render_overlays.py (without "
          "--placeholder), then assemble.py")


if __name__ == "__main__":
    main()
