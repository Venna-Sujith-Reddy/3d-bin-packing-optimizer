"""Random test instances.

Classes 1 to 8 follow the generator described by Martello, Pisinger and
Vigo (2000), which most 3D bin packing papers use for benchmarks.
Classes 1 to 5 use a 100x100x100 bin and five item "types". In class k,
an item is type k with probability 60% and each other type with 10%.

  type 1: l in [1, L/2],   w in [2W/3, W], h in [2H/3, H]   (thin in x)
  type 2: l in [2L/3, L],  w in [1, W/2],  h in [2H/3, H]   (thin in y)
  type 3: l in [2L/3, L],  w in [2W/3, W], h in [1, H/2]    (flat)
  type 4: l in [L/2, L],   w in [W/2, W],  h in [H/2, H]    (big)
  type 5: l in [1, L/2],   w in [1, W/2],  h in [1, H/2]    (small)

Class 6: sides in [1, 10], bin 10. Class 7: sides in [1, 35], bin 40.
Class 8: sides in [1, 100], bin 100.

The "ecommerce" class is my own synthetic mix of product-like shapes
(books, shoe boxes, mugs, phone boxes) packed into a 60x40x40 cm carton.
"""
from __future__ import annotations

import random

from .geometry import Box, Item

_TYPES = {
    1: ((0.0, 0.5), (2 / 3, 1.0), (2 / 3, 1.0)),
    2: ((2 / 3, 1.0), (0.0, 0.5), (2 / 3, 1.0)),
    3: ((2 / 3, 1.0), (2 / 3, 1.0), (0.0, 0.5)),
    4: ((0.5, 1.0), (0.5, 1.0), (0.5, 1.0)),
    5: ((0.0, 0.5), (0.0, 0.5), (0.0, 0.5)),
}

_PRODUCTS = [  # rough cm sizes, jittered below
    (23, 15, 3), (33, 20, 12), (12, 12, 10), (16, 9, 5), (30, 22, 8),
    (20, 20, 20), (40, 30, 10), (10, 8, 6), (25, 18, 15), (35, 25, 5),
]


def _side(rng: random.Random, lo: float, hi: float, cap: int) -> int:
    a = max(1, int(round(lo * cap)))
    b = max(a, int(hi * cap))
    return rng.randint(a, b)


def mpv(cls: int, n: int, seed: int) -> tuple[list[Item], Box]:
    rng = random.Random(seed * 1000 + cls)
    if cls in _TYPES:
        box = Box(100, 100, 100)
        items = []
        for i in range(n):
            t = cls if rng.random() < 0.6 else rng.choice([k for k in _TYPES if k != cls])
            (a, b), (c, d), (e, f) = _TYPES[t]
            items.append(Item(i, _side(rng, a, b, 100), _side(rng, c, d, 100), _side(rng, e, f, 100)))
        return items, box
    if cls == 6:
        box, lo, hi = Box(10, 10, 10), 1, 10
    elif cls == 7:
        box, lo, hi = Box(40, 40, 40), 1, 35
    elif cls == 8:
        box, lo, hi = Box(100, 100, 100), 1, 100
    else:
        raise ValueError(f"unknown class {cls}")
    items = [Item(i, rng.randint(lo, hi), rng.randint(lo, hi), rng.randint(lo, hi)) for i in range(n)]
    return items, box


def ecommerce(n: int, seed: int) -> tuple[list[Item], Box]:
    rng = random.Random(seed)
    items = []
    for i in range(n):
        l, w, h = rng.choice(_PRODUCTS)
        j = lambda v: max(1, v + rng.randint(-2, 2))  # noqa: E731
        items.append(Item(i, j(l), j(w), j(h)))
    return items, Box(60, 40, 40)


def generate(name: str, n: int, seed: int) -> tuple[list[Item], Box]:
    if name == "ecommerce":
        return ecommerce(n, seed)
    return mpv(int(name), n, seed)
