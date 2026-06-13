"""generate_video.py — generate AI video shots via Replicate (Kling v3).

SAFE BY DEFAULT: runs in --dry-run mode unless you pass --live.

Usage:
    python pipeline/generate_video.py episodes/001-drop-counter            # dry-run
    python pipeline/generate_video.py episodes/001-drop-counter --live    # real calls

Requires (live mode only): REPLICATE_API_TOKEN in .env and
    pip install replicate python-dotenv requests
Saves clips as episodes/<ep>/assets/shot_N.mp4
"""
import os
import subprocess
import sys
from pathlib import Path

import yaml

MODEL = "kwaivgi/kling-v3-video"
PRICE = 0.28
MIN_DUR = 5
MAX_DUR = 15


def load_env():
    try:
        from dotenv import load_dotenv
        load_dotenv()
    except ImportError:
        pass


def clamp_dur(dur):
    return max(MIN_DUR, min(MAX_DUR, round(dur)))


def trim(src, dst, duration):
    subprocess.run(["ffmpeg", "-y", "-i", str(src), "-t", str(duration),
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-an", str(dst)],
                   check=True, capture_output=True)


def main():
    if len(sys.argv) < 2:
        sys.exit("Usage: python pipeline/generate_video.py <episode_dir> [--live]")
    ep_dir = Path(sys.argv[1])
    live = "--live" in sys.argv
    cfg = yaml.safe_load((ep_dir / "config.yaml").read_text(encoding="utf-8"))
    shots = cfg["shots"]

    print(f"{'LIVE RUN' if live else 'DRY RUN (no cost)'} — "
          f"{len(shots)} shots, est. ~${len(shots)*PRICE:.2f}\n")
    for shot in shots:
        dur = float(shot["end"]) - float(shot["start"])
        print(f"--- Shot {shot['id']} ({dur:.1f}s → {clamp_dur(dur)}s) ---")
        print(shot["prompt"].strip(), "\n")

    if not live:
        print("Dry-run complete. Re-run with --live (requires REPLICATE_API_TOKEN in .env).")
        return

    load_env()
    token = os.getenv("REPLICATE_API_TOKEN")
    if not token:
        sys.exit("REPLICATE_API_TOKEN missing in .env")
    os.environ["REPLICATE_API_TOKEN"] = token

    import replicate, requests
    (ep_dir / "assets").mkdir(exist_ok=True)

    for shot in shots:
        dur = float(shot["end"]) - float(shot["start"])
        gen_dur = clamp_dur(dur)
        out = ep_dir / "assets" / f"shot_{shot['id']}.mp4"
        if out.exists():
            print(f"shot_{shot['id']}.mp4 exists — skipping.")
            continue
        print(f"Generating shot {shot['id']} ({gen_dur}s) ...")
        import time
        for attempt in range(5):
            prediction = replicate.models.predictions.create(
                MODEL,
                input={
                    "prompt": shot["prompt"].strip(),
                    "duration": gen_dur,
                    "aspect_ratio": "9:16",
                    "mode": "standard",
                    "generate_audio": False,
                },
            )
            print(f"  prediction {prediction.id} — polling...")
            while prediction.status not in ("succeeded", "failed", "canceled"):
                time.sleep(15)
                try:
                    prediction.reload()
                except Exception:
                    time.sleep(15)
                print(f"  status: {prediction.status}")
            if prediction.status == "succeeded":
                break
            if "Queue is full" in str(prediction.error):
                wait = 30 * (attempt + 1)
                print(f"  queue full, retrying in {wait}s...")
                time.sleep(wait)
            else:
                sys.exit(f"Shot {shot['id']} failed: {prediction.error}")
        else:
            sys.exit(f"Shot {shot['id']} failed after 5 retries: queue full")
        url = prediction.output if isinstance(prediction.output, str) else prediction.output[0]
        print(f"  downloading...")
        r = requests.get(url, stream=True, timeout=300)
        r.raise_for_status()
        raw = ep_dir / "assets" / f"shot_{shot['id']}_raw.mp4"
        raw.write_bytes(r.content)
        if dur < gen_dur - 0.1:
            trim(raw, out, dur)
            raw.unlink()
            print(f"  trimmed to {dur:.1f}s -> {out.name}")
        else:
            raw.rename(out)
            print(f"  saved -> {out.name}")

    print("\nAll shots done. Next: render_overlays.py then assemble.py")

if __name__ == "__main__":
    main()
