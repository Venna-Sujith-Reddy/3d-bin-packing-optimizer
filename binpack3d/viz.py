"""Draw packed bins with matplotlib."""
from __future__ import annotations

import math

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from mpl_toolkits.mplot3d.art3d import Poly3DCollection  # noqa: E402

from .geometry import Box, Solution  # noqa: E402


def _faces(x, y, z, dx, dy, dz):
    v = [(x, y, z), (x + dx, y, z), (x + dx, y + dy, z), (x, y + dy, z),
         (x, y, z + dz), (x + dx, y, z + dz), (x + dx, y + dy, z + dz), (x, y + dy, z + dz)]
    idx = [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (2, 3, 7, 6), (1, 2, 6, 5), (0, 3, 7, 4)]
    return [[v[i] for i in f] for f in idx]


def draw(solution: Solution, box: Box, path: str, title: str | None = None, max_bins: int = 6) -> None:
    groups = solution.by_bin()[:max_bins]
    cols = min(3, len(groups))
    rows = math.ceil(len(groups) / cols)
    fig = plt.figure(figsize=(4.2 * cols, 4.2 * rows))
    cmap = plt.get_cmap("tab20")
    for b, group in enumerate(groups):
        ax = fig.add_subplot(rows, cols, b + 1, projection="3d")
        for p in group:
            pc = Poly3DCollection(_faces(p.x, p.y, p.z, p.dx, p.dy, p.dz),
                                  facecolor=cmap(p.item_id % 20), edgecolor="k", linewidths=0.4, alpha=0.85)
            ax.add_collection3d(pc)
        ax.set_xlim(0, box.L)
        ax.set_ylim(0, box.W)
        ax.set_zlim(0, box.H)
        ax.set_box_aspect((box.L, box.W, box.H))
        fill = sum(p.dx * p.dy * p.dz for p in group) / box.volume
        ax.set_title(f"bin {b + 1}: {len(group)} items, {fill:.0%} full", fontsize=9)
        ax.set_xticks([])
        ax.set_yticks([])
        ax.set_zticks([])
    if title:
        fig.suptitle(title)
    fig.tight_layout()
    fig.savefig(path, dpi=110)
    plt.close(fig)
