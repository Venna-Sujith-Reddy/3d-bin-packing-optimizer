"""Lower bounds on the number of bins.

A lower bound tells us how far a heuristic answer can be from the best
possible one without solving the hard problem. If the heuristic hits the
bound, the heuristic answer is proven optimal.
"""
from __future__ import annotations

import math

from .geometry import Box, Item


def lb_volume(items: list[Item], box: Box) -> int:
    """Total item volume over bin volume, rounded up (often called L0)."""
    return math.ceil(sum(it.volume for it in items) / box.volume)


def lb_big_items(items: list[Item], box: Box) -> int:
    """Items bigger than half a bin can never share a bin with each other.

    So their count is a valid bound. We then add the volume bound on the
    remaining space: every small item must go in leftover space of the big
    bins or in new bins.
    """
    half = box.volume / 2
    big = [it for it in items if it.volume > half]
    small = [it for it in items if it.volume <= half]
    leftover = sum(box.volume - it.volume for it in big)
    rest = max(0, sum(it.volume for it in small) - leftover)
    return len(big) + math.ceil(rest / box.volume)


def lower_bound(items: list[Item], box: Box) -> int:
    return max(lb_volume(items, box), lb_big_items(items, box), 1 if items else 0)
