"""Command line: python -m binpack3d items.csv --bin 100 100 100 [--exact] [--png out.png]

items.csv has one item per line: length,width,height (a header line is skipped).
"""
from __future__ import annotations

import argparse
import csv
import json

from . import Box, Item, best_heuristic, lower_bound, solve_exact, validate
from .viz import draw


def main() -> None:
    ap = argparse.ArgumentParser(description="Pack boxes into as few bins as possible")
    ap.add_argument("items", help="CSV with length,width,height per row")
    ap.add_argument("--bin", nargs=3, type=int, required=True, metavar=("L", "W", "H"))
    ap.add_argument("--exact", action="store_true", help="also run the CP-SAT model")
    ap.add_argument("--time-limit", type=float, default=30.0)
    ap.add_argument("--no-rotation", action="store_true")
    ap.add_argument("--min-support", type=float, default=0.0, help="0 to 1, share of base that must rest on something")
    ap.add_argument("--png")
    ap.add_argument("--json")
    a = ap.parse_args()

    items = []
    with open(a.items) as f:
        for row in csv.reader(f):
            if not row or not row[0].strip().lstrip("-").isdigit():
                continue
            items.append(Item(len(items), *map(int, row[:3])))
    box = Box(*a.bin)
    rot = not a.no_rotation
    sol = best_heuristic(items, box, rot, a.min_support)
    if a.exact:
        sol = solve_exact(items, box, rot, a.time_limit, hint=sol)
    validate(sol, items, box, rot, a.min_support if not a.exact else 0.0)
    print(f"items={len(items)} lower_bound={lower_bound(items, box)} bins={sol.n_bins} "
          f"fill={sol.fill_rate(box):.1%} method={sol.method} optimal={sol.optimal} time={sol.runtime_s:.3f}s")
    if a.png:
        draw(sol, box, a.png)
    if a.json:
        with open(a.json, "w") as f:
            json.dump(sol.to_dict(), f, indent=1)


if __name__ == "__main__":
    main()
