"""render_overlays.py — create per-shot clips with counter + text overlays.

Two modes:
  --placeholder : generate solid-color clips per shot (zero API cost),
                  then burn in overlays + animated drop counter.
  default       : expects real generated clips in episodes/<ep>/assets/
                  named shot_1.mp4 ... shot_N.mp4, burns overlays on top.

Usage:
    python pipeline/render_overlays.py episodes/001-drop-counter --placeholder
    python pipeline/render_overlays.py episodes/001-drop-counter

Output: episodes/<ep>/assets/rendered_shot_N.mp4
Style (font, counter position, colors) is defined ONCE here, never per
episode — guarantees identical look across all episodes.
"""
import subprocess
import sys
from pathlib import Path

import yaml

# ---- GLOBAL STYLE (single source of truth for the whole series) ----
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
OVERLAY_FONTSIZE = 56
COUNTER_FONTSIZE = 72
OVERLAY_COLOR = "white"
COUNTER_COLOR = "white"
COUNTER_X = "80"            # bottom-left
COUNTER_Y = "h-220"
OVERLAY_Y = "h*0.18"        # upper third
BG_COLORS = ["0x0a0a14", "0x10101e", "0x141428", "0x10101e", "0x1e1428"]
FPS = 30
W, H = 1080, 1920


def esc(text: str) -> str:
    """Escape text for ffmpeg drawtext filter option."""
    return (text.replace("\\", "\\\\").replace(":", "\\:")
                .replace("'", "\\u0027").replace("%", "\\%"))


def wrap(text: str, width: int = 24) -> str:
    """Word-wrap so overlays fit the 1080px frame."""
    words, lines, cur = text.split(), [], ""
    for w_ in words:
        if cur and len(cur) + 1 + len(w_) > width:
            lines.append(cur)
            cur = w_
        else:
            cur = f"{cur} {w_}".strip()
    if cur:
        lines.append(cur)
    return "\n".join(lines)


def drawtext_overlay(text: str, start: float = None, end: float = None) -> str:
    safe = esc(wrap(text)).replace("\n", "\\n")  # ffmpeg drawtext newline escape
    f = (f"drawtext=fontfile={FONT}:text='{safe}'"
         f":fontsize={OVERLAY_FONTSIZE}:fontcolor={OVERLAY_COLOR}"
         f":borderw=4:bordercolor=black:line_spacing=14"
         f":x=(w-text_w)/2:y={OVERLAY_Y}")
    if start is not None:
        f += f":enable='between(t,{start},{end})'"
    return f


def drawtext_counter(c_from: int, c_to: int, dur: float) -> str:
    """Animated integer counter using ffmpeg eif (expr_int_format)."""
    if c_from == c_to:
        text = f"{c_from} drops"
    else:
        expr = f"{c_from}+({c_to}-{c_from})*t/{dur}"
        text = f"%{{eif\\:{expr}\\:d}} drops"
    return (f"drawtext=fontfile={FONT}"
            f":text='{text}'"
            f":fontsize={COUNTER_FONTSIZE}:fontcolor={COUNTER_COLOR}"
            f":borderw=4:bordercolor=black"
            f":x={COUNTER_X}:y={COUNTER_Y}")


def render_shot(ep_dir: Path, shot: dict, idx: int, placeholder: bool) -> Path:
    dur = float(shot["end"]) - float(shot["start"])
    out = ep_dir / "assets" / f"rendered_shot_{shot['id']}.mp4"

    filters = []
    if shot.get("overlay"):
        filters.append(drawtext_overlay(shot["overlay"]))
    if shot.get("overlay_mid"):
        rel = float(shot["overlay_mid_at"]) - float(shot["start"])
        filters.append(drawtext_overlay(shot["overlay_mid"], rel, dur))
    if shot.get("counter"):
        c = shot["counter"]
        filters.append(drawtext_counter(int(c["from"]), int(c["to"]), dur))
    vf = ",".join(filters) if filters else "null"

    if placeholder:
        color = BG_COLORS[idx % len(BG_COLORS)]
        src = ["-f", "lavfi", "-i",
               f"color=c={color}:s={W}x{H}:r={FPS}:d={dur}"]
    else:
        clip = ep_dir / "assets" / f"shot_{shot['id']}.mp4"
        if not clip.exists():
            sys.exit(f"Missing real clip: {clip} "
                     f"(run generate_video.py first, or use --placeholder)")
        src = ["-i", str(clip), "-t", f"{dur}"]

    cmd = (["ffmpeg", "-y"] + src +
           ["-vf", f"scale={W}:{H},{vf}",
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-an", str(out)])
    subprocess.run(cmd, check=True, capture_output=True)
    print(f"  rendered shot {shot['id']} ({dur:.1f}s) -> {out.name}")
    return out


def main() -> None:
    if len(sys.argv) < 2:
        sys.exit("Usage: python pipeline/render_overlays.py "
                 "<episode_dir> [--placeholder]")
    ep_dir = Path(sys.argv[1])
    placeholder = "--placeholder" in sys.argv
    cfg = yaml.safe_load((ep_dir / "config.yaml").read_text(encoding="utf-8"))

    mode = "PLACEHOLDER (no API cost)" if placeholder else "REAL clips"
    print(f"Rendering episode {cfg['episode']['number']:03d} [{mode}]")
    for i, shot in enumerate(cfg["shots"]):
        render_shot(ep_dir, shot, i, placeholder)
    print("Done. Next: python pipeline/assemble.py", ep_dir)


if __name__ == "__main__":
    main()
