"""Exact model: integer program solved with Google OR-Tools CP-SAT.

This is the relative position formulation of Chen, Lee and Shen (1995).
For every pair of items in the same bin, at least one of six statements
must hold: i is left of j, right of j, behind, in front, below or above.
Classic MILP versions write these with big-M constants. CP-SAT lets us
write them as implications ("if this flag is on, then x_i + dx_i <= x_j"),
which the solver propagates much better than big-M.

Variables per item i:
  bin_i in [0, U-1]       which bin it goes in (U = heuristic answer)
  x_i, y_i, z_i           corner position
  o_ir in {0,1}           orientation r chosen (exactly one)
Per pair (i, j):
  diff_ij                 1 if they are in different bins
  six position flags      left, right, behind, front, below, above
Objective: minimise max_i bin_i (bins are filled in order, so that is bins - 1).

Symmetry breaking: bins are interchangeable, so item k (sorted largest
first) may only use bins 0..k. Without this the solver wastes time on
relabelled copies of the same answer.
"""
from __future__ import annotations

import time

from ortools.sat.python import cp_model

from .bounds import lower_bound
from .geometry import Box, Item, Placement, Solution
from .heuristics import best_heuristic


def solve_exact(
    items: list[Item],
    box: Box,
    allow_rotation: bool = True,
    time_limit_s: float = 30.0,
    workers: int = 4,
    hint: Solution | None = None,
) -> Solution:
    t0 = time.perf_counter()
    if hint is None:
        hint = best_heuristic(items, box, allow_rotation)
    lb = lower_bound(items, box)
    if hint.n_bins == lb:
        # the heuristic already meets the bound, nothing to prove
        sol = Solution(hint.placements, hint.n_bins, "cp-sat", time.perf_counter() - t0, True)
        sol.extra = {"lower_bound": lb, "status": "HEURISTIC_MEETS_BOUND"}
        return sol

    order = sorted(items, key=lambda it: (it.volume, -it.id), reverse=True)
    n, U = len(order), hint.n_bins
    m = cp_model.CpModel()
    L = (box.L, box.W, box.H)

    bins, pos, size, orient = [], [], [], []
    for k, it in enumerate(order):
        bins.append(m.NewIntVar(0, min(k, U - 1), f"bin{k}"))
        opts = [o for o in it.orientations(allow_rotation) if box.fits(o)]
        flags = [m.NewBoolVar(f"o{k}_{r}") for r in range(len(opts))]
        m.AddExactlyOne(flags)
        orient.append((opts, flags))
        d = [sum(f * o[a] for f, o in zip(flags, opts)) for a in range(3)]
        size.append(d)
        p = [m.NewIntVar(0, L[a] - min(o[a] for o in opts), f"p{k}_{a}") for a in range(3)]
        for a in range(3):
            m.Add(p[a] + d[a] <= L[a])
        pos.append(p)

    for i in range(n):
        for j in range(i + 1, n):
            diff = m.NewBoolVar(f"diff{i}_{j}")
            m.Add(bins[i] != bins[j]).OnlyEnforceIf(diff)
            m.Add(bins[i] == bins[j]).OnlyEnforceIf(diff.Not())
            rel = []
            for a in range(3):
                before = m.NewBoolVar(f"b{i}_{j}_{a}")
                after = m.NewBoolVar(f"a{i}_{j}_{a}")
                m.Add(pos[i][a] + size[i][a] <= pos[j][a]).OnlyEnforceIf(before)
                m.Add(pos[j][a] + size[j][a] <= pos[i][a]).OnlyEnforceIf(after)
                rel += [before, after]
            m.AddBoolOr([diff] + rel)

    top = m.NewIntVar(lb - 1, U - 1, "top")
    m.AddMaxEquality(top, bins)
    m.Minimize(top)

    # warm start from the heuristic, remapping bins to respect the symmetry rule
    hp = {p.item_id: p for p in hint.placements}
    remap: dict[int, int] = {}
    for k, it in enumerate(order):
        p = hp[it.id]
        if p.bin not in remap:
            remap[p.bin] = len(remap)
        m.AddHint(bins[k], remap[p.bin])
        for a, v in enumerate((p.x, p.y, p.z)):
            m.AddHint(pos[k][a], v)
        opts, flags = orient[k]
        for f, o in zip(flags, opts):
            m.AddHint(f, int(o == (p.dx, p.dy, p.dz)))

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = time_limit_s
    solver.parameters.num_workers = workers
    status = solver.Solve(m)
    elapsed = time.perf_counter() - t0
    if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        sol = Solution(hint.placements, hint.n_bins, "cp-sat", elapsed, False)
        sol.extra = {"lower_bound": lb, "status": solver.StatusName(status)}
        return sol

    placements = []
    for k, it in enumerate(order):
        opts, flags = orient[k]
        dims = next(o for f, o in zip(flags, opts) if solver.Value(f))
        placements.append(Placement(it.id, solver.Value(bins[k]),
                                    *(solver.Value(pos[k][a]) for a in range(3)), *dims))
    # compact bin numbers in case a bin index was skipped
    used = sorted({p.bin for p in placements})
    ren = {b: i for i, b in enumerate(used)}
    placements = [Placement(p.item_id, ren[p.bin], p.x, p.y, p.z, p.dx, p.dy, p.dz) for p in placements]
    proved = status == cp_model.OPTIMAL or len(used) == lb
    sol = Solution(placements, len(used), "cp-sat", elapsed, proved)
    sol.extra = {"lower_bound": lb, "status": solver.StatusName(status),
                 "best_bound_bins": int(solver.BestObjectiveBound()) + 1}
    return sol
