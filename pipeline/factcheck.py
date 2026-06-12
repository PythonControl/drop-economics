"""factcheck.py — recompute episode math from config.yaml.

Usage:
    python pipeline/factcheck.py episodes/001-drop-counter/config.yaml

Outputs a verified summary plus a comment-ready fact-check block.
Pure stdlib + PyYAML. No API calls, no cost.
"""
import sys
from pathlib import Path

try:
    import yaml
except ImportError:
    sys.exit("PyYAML missing. Install with: pip install pyyaml")


def compute(m: dict) -> dict:
    net_worth = float(m["billionaire_net_worth_usd"])
    price = float(m["purchase_price_usd"])
    viewer_eur = float(m["viewer_net_worth_eur"])
    rate = float(m["eur_usd_rate"])
    water_eur_m3 = float(m["water_price_eur_per_m3"])
    drops_per_ml = float(m["drops_per_ml"])

    fraction = price / net_worth                      # e.g. 2e-10
    viewer_usd = viewer_eur * rate
    equiv_usd = viewer_usd * fraction                 # same fraction of viewer wealth
    equiv_eur = equiv_usd / rate
    water_eur_per_ml = water_eur_m3 / 1_000_000       # 1 m3 = 1,000,000 ml
    ml = equiv_eur / water_eur_per_ml
    drops = ml * drops_per_ml
    ratio = net_worth / viewer_usd

    return {
        "fraction": fraction,
        "fraction_pct": fraction * 100,
        "viewer_usd": viewer_usd,
        "equiv_usd": equiv_usd,
        "equiv_eur": equiv_eur,
        "ml": ml,
        "drops": drops,
        "wealth_ratio": ratio,
    }


def factcheck_block(m: dict, r: dict) -> str:
    return (
        f"${float(m['purchase_price_usd']):.0f} / "
        f"${float(m['billionaire_net_worth_usd']):.0e} "
        f"= {r['fraction']:.1e} of net worth. "
        f"Same fraction of €{float(m['viewer_net_worth_eur']):,.0f} "
        f"(~${r['viewer_usd']:,.0f}) = ${r['equiv_usd']:.7f}. "
        f"Tap water ≈ €{float(m['water_price_eur_per_m3']):.2f}/m³ → "
        f"~{r['ml']:.0f} ml ≈ {r['drops']:.0f} drops "
        f"({float(m['drops_per_ml']):.0f} drops/ml). Math checks out."
    )


def main(path: str) -> None:
    cfg = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    m = cfg["math"]
    r = compute(m)

    print("=" * 60)
    print(f"FACT CHECK — Episode {cfg['episode']['number']:03d}: "
          f"{cfg['episode']['title']}")
    print("=" * 60)
    print(f"Wealth ratio          : 1 : {r['wealth_ratio']:,.0f}")
    print(f"Purchase as fraction  : {r['fraction']:.2e} "
          f"({r['fraction_pct']:.8f} %)")
    print(f"Viewer equivalent     : ${r['equiv_usd']:.7f} "
          f"(€{r['equiv_eur']:.7f})")
    print(f"Water volume          : {r['ml']:.1f} ml")
    print(f"Drops                 : {r['drops']:.0f}")
    print("-" * 60)
    print("Comment-ready block:")
    print(factcheck_block(m, r))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Usage: python pipeline/factcheck.py <config.yaml>")
    main(sys.argv[1])
