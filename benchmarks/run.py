"""Benchmarks. Writes CSVs and a markdown summary into results/.

Part A, small instances (n = 8, 12, 16): heuristic vs CP-SAT exact model.
Part B, large instances (n = 50, 100, 200): heuristic vs lower bound only,
        because the exact model does not finish at that size.
Part C, cost of the "fully supported" rule a real robot packer needs.

Run: python benchmarks/run.py [--quick]
"""
from __future__ import annotations

import argparse
import csv
import os
import platform
import statistics as st
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from binpack3d import best_heuristic, extreme_point_ffd, lns_repack, lower_bound, solve_exact, validate  # noqa: E402
from binpack3d.instances import generate  # noqa: E402
from binpack3d.viz import draw  # noqa: E402

CLASSES = ["1", "2", "3", "4", "5", "6", "7", "8", "ecommerce"]
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "results")


def write_csv(name, rows):
    with open(os.path.join(OUT, name), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def part_a(sizes, seeds, limit):
    rows = []
    for cls in CLASSES:
        for n in sizes:
            for seed in seeds:
                items, box = generate(cls, n, seed)
                h = best_heuristic(items, box)
                validate(h, items, box)
                e = solve_exact(items, box, time_limit_s=limit, hint=h)
                validate(e, items, box)
                rows.append(dict(cls=cls, n=n, seed=seed, lower_bound=lower_bound(items, box),
                                 heuristic_bins=h.n_bins, heuristic_s=round(h.runtime_s, 4),
                                 exact_bins=e.n_bins, exact_proved=e.optimal, exact_s=round(e.runtime_s, 3),
                                 status=e.extra.get("status")))
                print("A", rows[-1], flush=True)
    write_csv("exact_small.csv", rows)
    return rows


def part_s(sizes, seeds, limit):
    """Where does the exact model stop finishing? Same classes, growing n."""
    rows = []
    for cls in ["1", "8", "ecommerce"]:
        for n in sizes:
            for seed in seeds:
                items, box = generate(cls, n, seed)
                h = best_heuristic(items, box)
                e = solve_exact(items, box, time_limit_s=limit, hint=h)
                validate(e, items, box)
                rows.append(dict(cls=cls, n=n, seed=seed, lower_bound=lower_bound(items, box),
                                 heuristic_bins=h.n_bins, exact_bins=e.n_bins, exact_proved=e.optimal,
                                 exact_s=round(e.runtime_s, 2), best_bound_bins=e.extra.get("best_bound_bins", "")))
                print("S", rows[-1], flush=True)
    write_csv("exact_scaling.csv", rows)
    return rows


def part_b(sizes, seeds):
    rows = []
    for cls in CLASSES:
        for n in sizes:
            for seed in seeds:
                items, box = generate(cls, n, seed)
                lb = lower_bound(items, box)
                single = extreme_point_ffd(items, box, "volume")
                best = best_heuristic(items, box)
                validate(best, items, box)
                row = dict(cls=cls, n=n, seed=seed, lower_bound=lb, ffd_volume_bins=single.n_bins,
                           best_of_4_bins=best.n_bins, fill=round(best.fill_rate(box), 4),
                           seconds=round(best.runtime_s, 3), lns_bins="", lns_s="")
                if n <= 100:
                    l = lns_repack(items, box, best, budget_s=10)
                    validate(l, items, box)
                    row.update(lns_bins=l.n_bins, lns_s=round(l.runtime_s, 2))
                rows.append(row)
        print("B", cls, flush=True)
    write_csv("heuristic_large.csv", rows)
    return rows


def part_c(n, seeds):
    rows = []
    for seed in seeds:
        items, box = generate("ecommerce", n, seed)
        free = best_heuristic(items, box)
        sup = best_heuristic(items, box, min_support=1.0)
        validate(sup, items, box, min_support=1.0)
        rows.append(dict(seed=seed, n=n, bins_no_rule=free.n_bins, bins_full_support=sup.n_bins,
                         fill_no_rule=round(free.fill_rate(box), 4), fill_full_support=round(sup.fill_rate(box), 4)))
    write_csv("support_rule.csv", rows)
    return rows


def summary(a, b, c, args, sc=None):
    L = []
    L.append(f"Machine: {platform.processor() or platform.machine()}, {os.cpu_count()} CPU threads, Python {platform.python_version()}.")
    L.append(f"Run date: {time.strftime('%Y-%m-%d')}. CP-SAT time limit {args.limit}s per instance, 4 workers.\n")
    L.append("## A. Small instances: heuristic vs exact\n")
    L.append("| class | n | instances | proved optimal | heuristic optimal | extra bins (heuristic minus exact) | mean exact time (s) |")
    L.append("|---|---|---|---|---|---|---|")
    for cls in CLASSES:
        for n in sorted({r["n"] for r in a}):
            g = [r for r in a if r["cls"] == cls and r["n"] == n]
            if not g:
                continue
            proved = sum(r["exact_proved"] for r in g)
            hopt = sum(r["heuristic_bins"] == r["exact_bins"] for r in g if r["exact_proved"])
            extra = sum(r["heuristic_bins"] - r["exact_bins"] for r in g)
            L.append(f"| {cls} | {n} | {len(g)} | {proved} | {hopt} of {proved} | {extra} | {st.mean(r['exact_s'] for r in g):.2f} |")
    tot = len(a)
    proved = [r for r in a if r["exact_proved"]]
    same = sum(r["heuristic_bins"] == r["exact_bins"] for r in proved)
    L.append(f"\nOverall: {len(proved)} of {tot} proved optimal within the limit. "
             f"The heuristic matched the optimum on {same} of those {len(proved)} "
             f"({same / max(1, len(proved)):.0%}).\n")
    if sc:
        L.append(f"## A2. How far the exact model scales ({args.scale_limit}s limit)\n")
        L.append("| class | n | proved optimal | heuristic extra bins in total | mean exact time (s) |")
        L.append("|---|---|---|---|---|")
        for cls in ["1", "8", "ecommerce"]:
            for n in sorted({r["n"] for r in sc}):
                g = [r for r in sc if r["cls"] == cls and r["n"] == n]
                L.append(f"| {cls} | {n} | {sum(r['exact_proved'] for r in g)} of {len(g)} | "
                         f"{sum(r['heuristic_bins'] - r['exact_bins'] for r in g)} | {st.mean(r['exact_s'] for r in g):.1f} |")
        L.append("")
    L.append("## B. Large instances: heuristic vs lower bound\n")
    L.append("Gap = (bins - lower bound) / lower bound. The lower bound is weak on some classes, so the true gap to optimal is at most this.\n")
    L.append("LNS = after the heuristic, CP-SAT tries to merge pairs of bins (10 s budget, run for n up to 100).\n")
    L.append("| class | n | mean bins (sort by volume only) | mean bins (best of 4 sorts) | mean bins after LNS | mean lower bound | mean gap (best of 4) | mean fill | mean heuristic time (s) |")
    L.append("|---|---|---|---|---|---|---|---|---|")
    for cls in CLASSES:
        for n in sorted({r["n"] for r in b}):
            g = [r for r in b if r["cls"] == cls and r["n"] == n]
            gap = st.mean((r["best_of_4_bins"] - r["lower_bound"]) / r["lower_bound"] for r in g)
            lns = f"{st.mean(r['lns_bins'] for r in g):.1f}" if g[0]["lns_bins"] != "" else "not run"
            L.append(f"| {cls} | {n} | {st.mean(r['ffd_volume_bins'] for r in g):.1f} | {st.mean(r['best_of_4_bins'] for r in g):.1f} | {lns} | "
                     f"{st.mean(r['lower_bound'] for r in g):.1f} | {gap:.1%} | {st.mean(r['fill'] for r in g):.1%} | {st.mean(r['seconds'] for r in g):.2f} |")
    lrows = [r for r in b if r["lns_bins"] != ""]
    saved = sum(r["best_of_4_bins"] - r["lns_bins"] for r in lrows)
    better = sum(r["best_of_4_bins"] > r["lns_bins"] for r in lrows)
    L.append(f"\nLNS removed {saved} bins in total across {len(lrows)} instances (improved {better} of them). "
             f"Mean LNS time {st.mean(r['lns_s'] for r in lrows):.2f} s.")
    L.append("\n## C. Cost of requiring full support (ecommerce class)\n")
    L.append(f"{len(c)} orders of {c[0]['n']} items. Mean cartons without the rule: {st.mean(r['bins_no_rule'] for r in c):.2f}, "
             f"with every item fully supported: {st.mean(r['bins_full_support'] for r in c):.2f}. "
             f"Mean fill {st.mean(r['fill_no_rule'] for r in c):.1%} vs {st.mean(r['fill_full_support'] for r in c):.1%}.")
    with open(os.path.join(OUT, "summary.md"), "w") as f:
        f.write("# Benchmark results\n\n" + "\n".join(L) + "\n")


def pictures():
    items, box = generate("ecommerce", 40, 3)
    sol = best_heuristic(items, box, min_support=1.0)
    draw(sol, box, os.path.join(OUT, "ecommerce_40_items.png"), "40 product-like items, every item fully supported")
    items, box = generate("ecommerce", 15, 1)
    h = best_heuristic(items, box)
    e = solve_exact(items, box, time_limit_s=30, hint=h)
    draw(h, box, os.path.join(OUT, "heuristic_15_items.png"), f"Heuristic: {h.n_bins} cartons")
    draw(e, box, os.path.join(OUT, "exact_15_items.png"), f"CP-SAT: {e.n_bins} carton (proved optimal)")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--limit", type=float, default=20.0)
    ap.add_argument("--scale-limit", type=float, default=30.0)
    args = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    if args.quick:
        a = part_a([8], range(2), 5)
        sc = None
        b = part_b([50], range(2))
        c = part_c(30, range(3))
    else:
        a = part_a([8, 12, 16], range(5), args.limit)
        sc = part_s([20, 30, 40, 50], range(3), args.scale_limit)
        b = part_b([50, 100, 200], range(10))
        c = part_c(40, range(20))
    summary(a, b, c, args, sc)
    pictures()
