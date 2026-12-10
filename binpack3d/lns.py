"""Large neighbourhood search: greedy first, then exact repair on small pieces.

The exact model is too slow for a whole 100 item order, but it is fast on
the 10 to 25 items that sit in two bins. So after the heuristic:

1. List every pair of bins whose items could fit in one bin by volume,
   emptiest pairs first.
2. Give the items of the pair to CP-SAT with a short time limit and ask:
   do these fit in ONE bin?
3. If yes, replace the two bins by the one. Start again from step 1.
4. Stop when no pair can be merged or the time budget runs out.

Every accepted step removes a bin, and CP-SAT answers are checked, so the
result is never worse than the heuristic. No support rule here: the exact
model does not model support yet.
"""
from __future__ import annotations

import time

from .exact import solve_exact
from .geometry import Box, Item, Placement, Solution
from .heuristics import best_heuristic


def lns_repack(
    items: list[Item], box: Box, start: Solution | None = None, allow_rotation: bool = True,
    budget_s: float = 20.0, pair_limit_s: float = 2.0, max_pair_items: int = 30,
) -> Solution:
    t0 = time.perf_counter()
    by_id = {it.id: it for it in items}
    sol = start or best_heuristic(items, box, allow_rotation)
    groups = sol.by_bin()
    merges = tried = 0
    failed: set[tuple[int, ...]] = set()  # item sets already shown not to fit in one bin
    progress = True
    while progress and time.perf_counter() - t0 < budget_s and len(groups) > 1:
        progress = False
        fill = [sum(p.dx * p.dy * p.dz for p in g) for g in groups]
        pairs = sorted(((fill[a] + fill[b], a, b) for a in range(len(groups)) for b in range(a + 1, len(groups))
                        if fill[a] + fill[b] <= box.volume
                        and tuple(sorted(p.item_id for p in groups[a] + groups[b])) not in failed))
        for _, weakest, other in pairs:
            if time.perf_counter() - t0 > budget_s:
                break
            ids = [p.item_id for p in groups[weakest] + groups[other]]
            if len(ids) > max_pair_items:
                continue
            tried += 1
            sub = [by_id[i] for i in ids]
            res = solve_exact(sub, box, allow_rotation, time_limit_s=pair_limit_s, workers=4)
            if res.n_bins != 1:
                failed.add(tuple(sorted(ids)))
            if res.n_bins == 1:
                merged = [Placement(p.item_id, 0, p.x, p.y, p.z, p.dx, p.dy, p.dz) for p in res.placements]
                groups = [g for i, g in enumerate(groups) if i not in (weakest, other)] + [merged]
                merges += 1
                progress = True
                break
    placements = []
    for b, g in enumerate(groups):
        placements += [Placement(p.item_id, b, p.x, p.y, p.z, p.dx, p.dy, p.dz) for p in g]
    out = Solution(placements, len(groups), sol.method + "+lns", time.perf_counter() - t0 + sol.runtime_s)
    out.extra = {"bins_before": sol.n_bins, "merges": merges, "pairs_tried": tried}
    return out
