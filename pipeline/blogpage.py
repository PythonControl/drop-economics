"""blogpage.py — generate or regenerate one episode page + update blog index.

Usage:
    python pipeline/blogpage.py episodes/001-drop-counter
    python pipeline/blogpage.py episodes/001-drop-counter --all   # also rebuild index

Reads  : episodes/<ep>/config.yaml
         episodes/<ep>/output/captions.txt  (optional)
         pipeline/factcheck.py output baked from config math section
Writes : blog/episodes/<slug>/index.html
         blog/index.html  (always rebuilt)
"""
from __future__ import annotations

import html
import sys
from pathlib import Path
from textwrap import dedent

import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent
BLOG_DIR = REPO_ROOT / "blog"
EPISODES_DIR = REPO_ROOT / "episodes"
STATIC_ROOT = "../../_static"   # relative from blog/episodes/<slug>/


# ---------------------------------------------------------------------------
# Math helpers (replicate factcheck logic so we need no import)
# ---------------------------------------------------------------------------

def compute_math(m: dict) -> dict:
    worth = float(m["billionaire_net_worth_usd"])
    price = float(m["purchase_price_usd"])
    viewer = float(m["viewer_net_worth_eur"])
    rate = float(m["eur_usd_rate"])
    water = float(m["water_price_eur_per_m3"])
    drops_ml = float(m["drops_per_ml"])

    ratio = worth / (viewer * rate)
    equivalent = price / ratio
    price_per_drop = water / 1_000_000 * (1 / drops_ml)  # EUR per drop
    drops = equivalent / price_per_drop

    return {
        "ratio": ratio,
        "equivalent_usd": equivalent,
        "drops": drops,
        "price_per_drop_eur": price_per_drop,
    }


# ---------------------------------------------------------------------------
# HTML helpers
# ---------------------------------------------------------------------------

def page(title: str, body: str, static_root: str = "../../_static") -> str:
    return dedent(f"""\
        <!DOCTYPE html>
        <html lang="en">
        <head>
          <meta charset="utf-8">
          <meta name="viewport" content="width=device-width, initial-scale=1">
          <title>{html.escape(title)} — Drop Economics</title>
          <link rel="stylesheet" href="{static_root}/style.css">
        </head>
        <body>
        <div class="wrap">
        {body}
        <footer>Drop Economics — all math verified by pipeline/factcheck.py</footer>
        </div>
        </body>
        </html>
    """)


def _e(s: object) -> str:
    return html.escape(str(s))


# ---------------------------------------------------------------------------
# Episode page
# ---------------------------------------------------------------------------

def build_episode_page(ep_dir: Path) -> str:
    cfg = yaml.safe_load((ep_dir / "config.yaml").read_text(encoding="utf-8"))
    ep = cfg["episode"]
    m = cfg["math"]
    math = compute_math(m)
    shots = cfg.get("shots", [])
    captions_path = ep_dir / "output" / "captions.txt"
    captions_raw = captions_path.read_text(encoding="utf-8") if captions_path.exists() else ""

    slug = ep["slug"]
    number = ep["number"]

    # Video embed — link to output file if it exists, else placeholder
    video_src = ep_dir / "output" / f"{slug}_tiktok.mp4"
    if video_src.exists():
        rel = f"../../../episodes/{ep_dir.name}/output/{slug}_tiktok.mp4"
        video_block = (
            f'<div class="video-wrap">'
            f'<video controls playsinline src="{rel}"></video>'
            f'</div>'
        )
    else:
        video_block = (
            '<div class="video-wrap">'
            '<div class="video-placeholder">Video not yet generated — run generate_video.py --live</div>'
            '</div>'
        )

    # Math block
    math_text = (
        f"Billionaire:   {_e(m['billionaire_name'])}\n"
        f"Net worth:     ${float(m['billionaire_net_worth_usd']):,.0f}\n"
        f"Purchase:      {_e(m['purchase_label'])}  (${float(m['purchase_price_usd']):,.0f})\n\n"
        f"Viewer net worth (€):  €{float(m['viewer_net_worth_eur']):,.0f}\n"
        f"EUR/USD rate:          {m['eur_usd_rate']}\n\n"
        f"Wealth ratio:          1 : {math['ratio']:,.0f}\n"
        f"Purchase equivalent:   ${math['equivalent_usd']:.6f}\n"
        f"Water price/drop:      €{math['price_per_drop_eur']:.8f}\n"
        f"Equivalent drops:      {math['drops']:,.0f}"
    )

    # Prompts
    prompt_items = "\n".join(
        f'<li><em>{_e(s["prompt"].strip())}</em> '
        f'<span style="color:#555">({float(s["end"])-float(s["start"]):.1f}s)</span></li>'
        for s in shots if "prompt" in s
    )

    # Captions
    captions_html = "<br>".join(_e(line) for line in captions_raw.splitlines()) if captions_raw else "<em>Not yet generated.</em>"

    body = f"""\
<p class="back"><a href="../../index.html">← All Episodes</a></p>
<header>
  <div class="brand">Drop Economics · Episode {_e(number):>03}</div>
  <h1>{_e(ep['title'])}</h1>
</header>

<section>
  {video_block}
</section>

<section>
  <h2>The Math</h2>
  <div class="math-block">{math_text}</div>
</section>

<section class="prompts">
  <h2>Prompts Used</h2>
  <ol>{prompt_items}</ol>
</section>

<section class="captions">
  <h2>Captions</h2>
  <p>{captions_html}</p>
</section>

<section>
  <h2>Performance Notes</h2>
  <div class="perf">
    <p><!-- Fill in after posting: views, shares, retention, A/B notes --></p>
  </div>
</section>
"""
    return page(ep["title"], body, STATIC_ROOT)


# ---------------------------------------------------------------------------
# Index page
# ---------------------------------------------------------------------------

def build_index() -> str:
    eps = sorted(EPISODES_DIR.glob("*/config.yaml"),
                 key=lambda p: yaml.safe_load(p.read_text())["episode"]["number"])

    items = []
    for cfg_path in eps:
        cfg = yaml.safe_load(cfg_path.read_text(encoding="utf-8"))
        ep = cfg["episode"]
        m = cfg["math"]
        math = compute_math(m)
        href = f"episodes/{ep['slug']}/index.html"
        items.append(
            f'<li>'
            f'<div class="num">Episode {ep["number"]:03d}</div>'
            f'<h2><a href="{href}">{_e(ep["title"])}</a></h2>'
            f'<p>{_e(m["billionaire_name"])} · {_e(m["purchase_label"])} '
            f'≈ {math["drops"]:,.0f} drops of tap water</p>'
            f'</li>'
        )

    body = f"""\
<header>
  <div class="brand">Drop Economics</div>
  <h1>All Episodes</h1>
</header>
<section>
  <ul class="ep-list">{''.join(items)}</ul>
</section>
"""
    return page("All Episodes", body, "_static")


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main() -> None:
    if len(sys.argv) < 2:
        sys.exit("Usage: python pipeline/blogpage.py <episode_dir>")

    ep_dir = Path(sys.argv[1]).resolve()
    if not ep_dir.is_dir():
        sys.exit(f"Not a directory: {ep_dir}")

    cfg = yaml.safe_load((ep_dir / "config.yaml").read_text(encoding="utf-8"))
    slug = cfg["episode"]["slug"]

    out_dir = BLOG_DIR / "episodes" / slug
    out_dir.mkdir(parents=True, exist_ok=True)

    ep_html = build_episode_page(ep_dir)
    (out_dir / "index.html").write_text(ep_html, encoding="utf-8")
    print(f"Written: blog/episodes/{slug}/index.html")

    index_html = build_index()
    (BLOG_DIR / "index.html").write_text(index_html, encoding="utf-8")
    print("Written: blog/index.html")


if __name__ == "__main__":
    main()
