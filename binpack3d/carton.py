"""Pick the smallest carton for an order.

Warehouses keep a short list of box sizes. Shipping air costs money, so for
each order we want the smallest box the items fit in. We try cartons from
smallest volume up: skip any whose volume is below the items' total, then
run the packer and accept the first carton that holds everything in one bin.
If the heuristic fails on a carton it is skipped, so the answer is a safe
choice but not always the smallest possible one.
"""
from __future__ import annotations

from .geometry import Box, Item, Solution
from .heuristics import best_heuristic


def choose_carton(
    items: list[Item], cartons: list[Box], allow_rotation: bool = True, min_support: float = 0.0
) -> tuple[Box, Solution] | None:
    need = sum(it.volume for it in items)
    for box in sorted(cartons, key=lambda b: (b.volume, b.H)):
        if box.volume < need:
            continue
        if not all(any(box.fits(o) for o in it.orientations(allow_rotation)) for it in items):
            continue
        sol = best_heuristic(items, box, allow_rotation, min_support)
        if sol.n_bins == 1:
            return box, sol
    return None
