import random

import pytest

from binpack3d import Box, Item, Placement, Solution, best_heuristic, choose_carton, extreme_point_ffd, lower_bound, solve_exact, validate
from binpack3d.instances import generate


def cubes(n, s=1):
    return [Item(i, s, s, s) for i in range(n)]


def test_eight_unit_cubes_fill_one_bin_exactly():
    box = Box(2, 2, 2)
    sol = best_heuristic(cubes(8), box)
    validate(sol, cubes(8), box)
    assert sol.n_bins == 1
    assert sol.fill_rate(box) == 1.0


def test_ninth_cube_opens_second_bin():
    box = Box(2, 2, 2)
    sol = best_heuristic(cubes(9), box)
    assert sol.n_bins == 2 == lower_bound(cubes(9), box)


def test_rotation_is_needed_for_a_tall_box():
    box = Box(1, 1, 3)
    items = [Item(0, 3, 1, 1)]
    assert best_heuristic(items, box).n_bins == 1
    with pytest.raises(ValueError):
        best_heuristic(items, box, allow_rotation=False)


def test_validate_catches_overlap():
    box = Box(2, 2, 2)
    items = cubes(2)
    bad = Solution([Placement(0, 0, 0, 0, 0, 1, 1, 1), Placement(1, 0, 0, 0, 0, 1, 1, 1)], 1, "x")
    with pytest.raises(ValueError, match="overlap"):
        validate(bad, items, box)


def test_validate_catches_item_outside_bin():
    box = Box(2, 2, 2)
    bad = Solution([Placement(0, 0, 1, 1, 1, 2, 1, 1)], 1, "x")
    with pytest.raises(ValueError, match="sticks out"):
        validate(bad, [Item(0, 2, 1, 1)], box)


def test_validate_catches_missing_item():
    box = Box(2, 2, 2)
    bad = Solution([Placement(0, 0, 0, 0, 0, 1, 1, 1)], 1, "x")
    with pytest.raises(ValueError, match="not placed"):
        validate(bad, cubes(2), box)


def test_validate_catches_floating_item_when_support_required():
    box = Box(2, 2, 2)
    floating = Solution([Placement(0, 0, 0, 0, 1, 1, 1, 1)], 1, "x")
    validate(floating, cubes(1), box)  # fine without the rule
    with pytest.raises(ValueError, match="supported"):
        validate(floating, cubes(1), box, min_support=1.0)


@pytest.mark.parametrize("cls", ["1", "2", "3", "4", "5", "6", "7", "8", "ecommerce"])
@pytest.mark.parametrize("seed", range(3))
def test_heuristic_is_always_legal_and_above_bound(cls, seed):
    items, box = generate(cls, 40, seed)
    for sort in ("volume", "height", "area", "max_side"):
        sol = extreme_point_ffd(items, box, sort)
        validate(sol, items, box)
        assert sol.n_bins >= lower_bound(items, box)


@pytest.mark.parametrize("seed", range(3))
def test_full_support_rule_is_respected(seed):
    items, box = generate("ecommerce", 30, seed)
    sol = best_heuristic(items, box, min_support=1.0)
    validate(sol, items, box, min_support=1.0)


def test_exact_closes_the_gap_on_a_small_order():
    # ecommerce seed 1, 15 items: the heuristic needs 2 cartons, CP-SAT proves 1 is enough
    items, _ = generate("ecommerce", 15, 1)
    h = best_heuristic(items, Box(60, 40, 40))
    e = solve_exact(items, Box(60, 40, 40), time_limit_s=20, hint=h)
    validate(e, items, Box(60, 40, 40))
    assert (h.n_bins, e.n_bins) == (2, 1)
    assert e.optimal


@pytest.mark.parametrize("seed", range(5))
def test_exact_never_worse_and_always_legal(seed):
    items, box = generate("4", 10, seed)
    h = best_heuristic(items, box)
    e = solve_exact(items, box, time_limit_s=10, hint=h)
    validate(e, items, box)
    assert lower_bound(items, box) <= e.n_bins <= h.n_bins


def test_exact_matches_brute_force_on_tiny_instances():
    # 1D-like case where the answer is easy to count by hand:
    # items of length 3,3,2,2,2 in a bin of length 6 (other sides fixed) need 2 bins
    box = Box(6, 1, 1)
    items = [Item(i, l, 1, 1) for i, l in enumerate([3, 3, 2, 2, 2])]
    e = solve_exact(items, box, allow_rotation=False, time_limit_s=5)
    assert e.n_bins == 2 and e.optimal


def test_carton_choice_takes_smallest_box_that_fits():
    cartons = [Box(10, 10, 10), Box(20, 10, 10), Box(20, 20, 20)]
    items = [Item(0, 10, 10, 10), Item(1, 10, 10, 10)]
    box, sol = choose_carton(items, cartons)
    assert box == Box(20, 10, 10)
    validate(sol, items, box)


def test_carton_choice_returns_none_when_nothing_fits():
    assert choose_carton([Item(0, 30, 30, 30)], [Box(20, 20, 20)]) is None


def test_lower_bound_counts_big_items():
    box = Box(10, 10, 10)
    items = [Item(i, 9, 9, 9) for i in range(3)]  # each over half the volume
    assert lower_bound(items, box) == 3


def test_results_are_deterministic():
    items, box = generate("8", 60, 7)
    a = best_heuristic(items, box)
    b = best_heuristic(list(reversed(items)), box)
    assert a.n_bins == b.n_bins
    assert sorted((p.item_id, p.bin, p.x, p.y, p.z) for p in a.placements) == \
        sorted((p.item_id, p.bin, p.x, p.y, p.z) for p in b.placements)


@pytest.mark.parametrize("seed", range(3))
def test_lns_never_worse_and_legal(seed):
    from binpack3d import lns_repack
    items, box = generate("8", 60, seed)
    h = best_heuristic(items, box)
    out = lns_repack(items, box, h, budget_s=5)
    validate(out, items, box)
    assert lower_bound(items, box) <= out.n_bins <= h.n_bins


def test_lns_removes_a_bin_where_greedy_wastes_one():
    # ecommerce seed 3, 100 items: greedy uses 7 cartons, two of them merge into one
    from binpack3d import lns_repack
    items, box = generate("ecommerce", 100, 3)
    h = best_heuristic(items, box)
    out = lns_repack(items, box, h, budget_s=20)
    validate(out, items, box)
    assert (h.n_bins, out.n_bins) == (7, 6)
