"""Basic geometry for axis aligned 3D packing.

Coordinates follow the usual convention: x runs along the bin length,
y along the width and z is height. A placement stores the corner closest
to the origin plus the item dimensions in the orientation it was placed.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from itertools import permutations


@dataclass(frozen=True)
class Item:
    id: int
    l: int
    w: int
    h: int

    @property
    def volume(self) -> int:
        return self.l * self.w * self.h

    def orientations(self, allow_rotation: bool = True) -> list[tuple[int, int, int]]:
        """Distinct (dx, dy, dz) the item can take. A cube has one, a brick six."""
        if not allow_rotation:
            return [(self.l, self.w, self.h)]
        out: list[tuple[int, int, int]] = []
        for p in permutations((self.l, self.w, self.h)):
            if p not in out:
                out.append(p)
        return out


@dataclass(frozen=True)
class Box:
    """The container. Every bin in a problem has the same size."""
    L: int
    W: int
    H: int

    @property
    def volume(self) -> int:
        return self.L * self.W * self.H

    def fits(self, dims: tuple[int, int, int]) -> bool:
        return dims[0] <= self.L and dims[1] <= self.W and dims[2] <= self.H


@dataclass(frozen=True)
class Placement:
    item_id: int
    bin: int
    x: int
    y: int
    z: int
    dx: int
    dy: int
    dz: int

    @property
    def top(self) -> int:
        return self.z + self.dz


def overlaps(a: Placement, b: Placement) -> bool:
    """True if two boxes share interior volume. Touching faces is fine."""
    return (
        a.x < b.x + b.dx and b.x < a.x + a.dx
        and a.y < b.y + b.dy and b.y < a.y + a.dy
        and a.z < b.z + b.dz and b.z < a.z + a.dz
    )


def footprint_overlap(a: Placement, b: Placement) -> int:
    """Area shared by the xy projections of two boxes."""
    ox = min(a.x + a.dx, b.x + b.dx) - max(a.x, b.x)
    oy = min(a.y + a.dy, b.y + b.dy) - max(a.y, b.y)
    return max(ox, 0) * max(oy, 0)


def support_ratio(p: Placement, others: list[Placement]) -> float:
    """Share of the item's base that rests on the floor or on items directly below."""
    if p.z == 0:
        return 1.0
    base = p.dx * p.dy
    supported = sum(footprint_overlap(p, o) for o in others if o.top == p.z)
    return supported / base


@dataclass
class Solution:
    placements: list[Placement]
    n_bins: int
    method: str
    runtime_s: float = 0.0
    optimal: bool | None = None
    extra: dict = field(default_factory=dict)

    def fill_rate(self, box: Box) -> float:
        used = sum(p.dx * p.dy * p.dz for p in self.placements)
        return used / (self.n_bins * box.volume) if self.n_bins else 0.0

    def by_bin(self) -> list[list[Placement]]:
        out: list[list[Placement]] = [[] for _ in range(self.n_bins)]
        for p in self.placements:
            out[p.bin].append(p)
        return out

    def to_dict(self) -> dict:
        return {
            "method": self.method,
            "n_bins": self.n_bins,
            "runtime_s": self.runtime_s,
            "optimal": self.optimal,
            "placements": [p.__dict__ for p in self.placements],
        }


def validate(
    solution: Solution,
    items: list[Item],
    box: Box,
    allow_rotation: bool = True,
    min_support: float = 0.0,
) -> None:
    """Raise ValueError if the packing is not legal. Returns None when it is."""
    by_id = {it.id: it for it in items}
    seen: set[int] = set()
    for p in solution.placements:
        if p.item_id not in by_id:
            raise ValueError(f"unknown item {p.item_id}")
        if p.item_id in seen:
            raise ValueError(f"item {p.item_id} placed twice")
        seen.add(p.item_id)
        if (p.dx, p.dy, p.dz) not in by_id[p.item_id].orientations(allow_rotation):
            raise ValueError(f"item {p.item_id} has dims that are not one of its orientations")
        if not (0 <= p.bin < solution.n_bins):
            raise ValueError(f"item {p.item_id} in bin {p.bin}, but only {solution.n_bins} bins")
        if min(p.x, p.y, p.z) < 0 or p.x + p.dx > box.L or p.y + p.dy > box.W or p.z + p.dz > box.H:
            raise ValueError(f"item {p.item_id} sticks out of the bin")
    if seen != set(by_id):
        raise ValueError(f"items not placed: {sorted(set(by_id) - seen)}")
    for b, group in enumerate(solution.by_bin()):
        if not group:
            raise ValueError(f"bin {b} is empty, so n_bins is overstated")
        for i in range(len(group)):
            for j in range(i + 1, len(group)):
                if overlaps(group[i], group[j]):
                    raise ValueError(f"items {group[i].item_id} and {group[j].item_id} overlap")
        if min_support > 0:
            for p in group:
                r = support_ratio(p, group)
                if r + 1e-9 < min_support:
                    raise ValueError(f"item {p.item_id} only {r:.0%} supported")
