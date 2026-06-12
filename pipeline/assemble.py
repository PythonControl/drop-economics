"""assemble.py — concatenate rendered shots, mix sound, export per platform.

Usage:
    python pipeline/assemble.py episodes/001-drop-counter

Inputs : episodes/<ep>/assets/rendered_shot_N.mp4
         episodes/<ep>/assets/sound_*.mp3 (optional; silent if missing)
Outputs: episodes/<ep>/output/<slug>_tiktok.mp4
         episodes/<ep>/output/<slug>_reels.mp4
         episodes/<ep>/output/<slug>_shorts.mp4
         episodes/<ep>/output/captions.txt
Also prints a loop-check (first vs last frame similarity hint).
"""
import subprocess
import sys
from pathlib import Path

import yaml

PLATFORMS = ["tiktok", "reels", "shorts"]


def run(cmd: list) -> None:
    subprocess.run(cmd, check=True, capture_output=True)


def main() -> None:
    if len(sys.argv) != 2:
        sys.exit("Usage: python pipeline/assemble.py <episode_dir>")
    ep_dir = Path(sys.argv[1])
    cfg = yaml.safe_load((ep_dir / "config.yaml").read_text(encoding="utf-8"))
    slug = cfg["episode"]["slug"]
    assets, outdir = ep_dir / "assets", ep_dir / "output"
    outdir.mkdir(exist_ok=True)

    # 1) concat list
    shots = sorted(assets.glob("rendered_shot_*.mp4"),
                   key=lambda p: int(p.stem.split("_")[-1]))
    if not shots:
        sys.exit("No rendered shots. Run render_overlays.py first.")
    concat = assets / "concat.txt"
    concat.write_text("".join(f"file '{p.resolve()}'\n" for p in shots),
                      encoding="utf-8")

    master = outdir / f"{slug}_master.mp4"
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat),
         "-c:v", "libx264", "-pix_fmt", "yuv420p", str(master)])
    print(f"Master assembled: {master.name}")

    # 2) optional audio mix (any sound_*.mp3 present are mixed in order)
    sounds = sorted(assets.glob("sound_*.mp3"))
    final = master
    if sounds:
        mixed = outdir / f"{slug}_with_audio.mp4"
        inputs = []
        for s in sounds:
            inputs += ["-i", str(s)]
        n = len(sounds)
        amix = (f"amix=inputs={n}:duration=longest" if n > 1
                else "anull")
        run(["ffmpeg", "-y", "-i", str(master)] + inputs +
            ["-filter_complex", f"[1:a]{amix}[a]" if n == 1 else
             "".join(f"[{i+1}:a]" for i in range(n)) + f"{amix}[a]",
             "-map", "0:v", "-map", "[a]", "-shortest",
             "-c:v", "copy", str(mixed)])
        final = mixed
        print(f"Audio mixed: {mixed.name}")
    else:
        print("No sound_*.mp3 found — exporting silent "
              "(fine for placeholder runs).")

    # 3) loop check: extract first + last frame for manual comparison
    for name, sel in [("first", "eq(n\\,0)"), ("last", None)]:
        png = outdir / f"loopcheck_{name}.png"
        if sel:
            run(["ffmpeg", "-y", "-i", str(final), "-vf", f"select={sel}",
                 "-frames:v", "1", str(png)])
        else:
            run(["ffmpeg", "-y", "-sseof", "-0.1", "-i", str(final),
                 "-frames:v", "1", str(png)])
    print("Loop check frames saved (compare loopcheck_first/last.png).")

    # 4) platform exports (same video, separate files + captions)
    for p in PLATFORMS:
        out = outdir / f"{slug}_{p}.mp4"
        run(["ffmpeg", "-y", "-i", str(final), "-c", "copy", str(out)])
        print(f"Export: {out.name}")

    caps = cfg.get("captions", {})
    captions_txt = outdir / "captions.txt"
    captions_txt.write_text(
        "TIKTOK:\n" + caps.get("tiktok", "").strip() +
        "\n\nREELS:\n" + caps.get("reels", "").strip() +
        "\n\nSHORTS TITLE:\n" + caps.get("shorts_title", "").strip() + "\n",
        encoding="utf-8")
    print(f"Captions written: {captions_txt.name}")
    print("\nDONE. Episode output in:", outdir)


if __name__ == "__main__":
    main()
