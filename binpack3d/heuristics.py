"""Extreme point first fit decreasing.

Idea (Crainic, Perboli and Tadei, 2008): when a box is placed, the only
spots worth trying for the next box are the corners it creates, pushed
back towards the walls until they hit something. Those corners are the
"extreme points". Trying only them keeps the search small while still
finding tight packings.

Algorithm:
1. Sort items, biggest first (several sort keys are tried, best result wins).
2. For each item, walk the open bins in order. In a bin, try the extreme
   points from lowest and furthest back first, and each orientation of the
   item. Take the first spot that is inside the bin, does not overlap
   anything and is supported well enough.
3. If no open bin takes it, open a new bin.
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field

from .geometry import Box, Item, Placement, Solution, overlaps, support_ratio

SORT_KEYS = {
    "volume": lambda it: (it.volume, max(it.l, it.w, it.h)),
    "height": lambda it: (it.h, it.volume),
    "area": lambda it: (it.l * it.w, it.h),
    "max_side": lambda it: (max(it.l, it.w, it.h), it.volume),
}


@dataclass
class _Bin:
    index: int
    placements: list[Placement] = field(default_factory=list)
    points: set[tuple[int, int, int]] = field(default_factory=lambda: {(0, 0, 0)})


def _project(pt: tuple[int, int, int], axis: int, placed: list[Placement]) -> tuple[int, int, int]:
    """Slide a point towards 0 along one axis until it meets a box face or the wall."""
    x, y, z = pt
    best = 0
    for q in placed:
        lo = (q.x, q.y, q.z)
        size = (q.dx, q.dy, q.dz)
        far = lo[axis] + size[axis]
        if far > pt[axis]:
            continue
        # the point must sit inside the face of q on the other two axes
        inside = True
        for a in range(3):
            if a == axis:
                continue
            if not (lo[a] <= pt[a] < lo[a] + size[a]):
                inside = False
                break
        if inside and far > best:
            best = far
    out = [x, y, z]
    out[axis] = best
    return tuple(out)  # type: ignore[return-value]


def _new_points(p: Placement, placed: list[Placement]) -> set[tuple[int, int, int]]:
    corners = [
        ((p.x + p.dx, p.y, p.z), (1, 2)),
        ((p.x, p.y + p.dy, p.z), (0, 2)),
        ((p.x, p.y, p.z + p.dz), (0, 1)),
    ]
    pts: set[tuple[int, int, int]] = set()
    for corner, axes in corners:
        pts.add(corner)
        for ax in axes:
            pts.add(_project(corner, ax, placed))
    return pts


def _inside_any(pt: tuple[int, int, int], placed: list[Placement]) -> bool:
    x, y, z = pt
    return any(
        q.x <= x < q.x + q.dx and q.y <= y < q.y + q.dy and q.z <= z < q.z + q.dz for q in placed
    )


def _try_bin(item: Item, b: _Bin, box: Box, allow_rotation: bool, min_support: float) -> Placement | None:
    for (x, y, z) in sorted(b.points, key=lambda t: (t[2], t[1], t[0])):
        for dx, dy, dz in item.orientations(allow_rotation):
            if x + dx > box.L or y + dy > box.W or z + dz > box.H:
                continue
            cand = Placement(item.id, b.index, x, y, z, dx, dy, dz)
            if any(overlaps(cand, q) for q in b.placements):
                continue
            if min_support > 0 and support_ratio(cand, b.placements) + 1e-9 < min_support:
                continue
            return cand
    return None


def extreme_point_ffd(
    items: list[Item],
    box: Box,
    sort: str = "volume",
    allow_rotation: bool = True,
    min_support: float = 0.0,
) -> Solution:
    t0 = time.perf_counter()
    key = SORT_KEYS[sort]
    order = sorted(items, key=lambda it: (key(it), -it.id), reverse=True)
    bins: list[_Bin] = []
    for it in order:
        if not any(box.fits(o) for o in it.orientations(allow_rotation)):
            raise ValueError(f"item {it.id} ({it.l}x{it.w}x{it.h}) does not fit in the bin")
        placed = None
        for b in bins:
            placed = _try_bin(it, b, box, allow_rotation, min_support)
            if placed:
                break
        if placed is None:
            b = _Bin(len(bins))
            bins.append(b)
            placed = _try_bin(it, b, box, allow_rotation, min_support)
            assert placed is not None  # an empty bin always takes an item that fits
        b = bins[placed.bin]
        b.placements.append(placed)
        b.points |= _new_points(placed, b.placements)
        b.points = {pt for pt in b.points if not _inside_any(pt, b.placements)}
    placements = [p for b in bins for p in b.placements]
    return Solution(placements, len(bins), f"ep-ffd/{sort}", time.perf_counter() - t0)


def best_heuristic(
    items: list[Item], box: Box, allow_rotation: bool = True, min_support: float = 0.0
) -> Solution:
    """Run every sort order and keep the one with fewest bins (ties: first in SORT_KEYS)."""
    t0 = time.perf_counter()
    runs = [extreme_point_ffd(items, box, s, allow_rotation, min_support) for s in SORT_KEYS]
    best = min(runs, key=lambda s: s.n_bins)
    best.extra["tried"] = {s.method: s.n_bins for s in runs}
    best.runtime_s = time.perf_counter() - t0
    return best
