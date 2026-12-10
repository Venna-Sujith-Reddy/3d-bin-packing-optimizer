# 3D bin packing optimizer

Packs a list of boxes into as few cartons as possible. It has a fast
heuristic for real time use, an exact CP-SAT model that proves optimal
answers on small orders, a repair step that uses the exact model to merge
cartons the heuristic left half empty, and a browser demo.

This is the problem a fulfilment centre solves for every order (which
carton, how to stack it), and the one a palletizing robot solves for every
pallet.

![40 item order packed by the heuristic](results/ecommerce_40_items.png)

## What is in here

| part | file | what it does |
|---|---|---|
| Heuristic | `binpack3d/heuristics.py` | Extreme point first fit decreasing, tried with 4 sort orders, keeps the best. Optional support rule so nothing floats. |
| Exact model | `binpack3d/exact.py` | CP-SAT (OR-Tools) model with orientation choice, no overlap, symmetry breaking and the heuristic as a starting hint. Proves optimality or reports the best bound. |
| Repair (LNS) | `binpack3d/lns.py` | Large neighbourhood search: picks two cartons, asks CP-SAT whether their items fit in one, merges them if so. |
| Lower bounds | `binpack3d/bounds.py` | Volume bound and a big item bound, used to judge the heuristic on big orders where the exact model cannot finish. |
| Carton choice | `binpack3d/carton.py` | Picks the cheapest carton size from a list. |
| Checker | `binpack3d/geometry.py` | `validate()` rejects any overlap, item outside the carton, wrong orientation, missing item or floating item. Every result in the benchmarks goes through it. |
| Browser demo | `demo/` | The heuristic ported to JavaScript, drawn with three.js. A Node test checks it gives the same answer as Python on 12 instances. |

## Results

All numbers come from `python benchmarks/run.py` on a 4 thread CPU and
are in `results/summary.md` with the raw CSV files beside it.

Test data: the 8 standard instance classes of Martello, Pisinger and Vigo
(2000), plus an "ecommerce" class I made with typical product sizes and a
60 x 40 x 40 carton.

**Small orders (8 to 16 items), 135 instances.** CP-SAT proved the optimum
on all 135, with a mean time under 1 s in every group. The heuristic alone
matched the optimum on 123 of 135 (91%). When it missed, it used one extra
carton.

**How far exact goes (30 s limit).** At 40 items the exact model still
proved optimal on most instances (8 of 9 across three classes), at 50 items
on 4 of 9. Past that you need the heuristic. These counts depend on the
time limit and the machine.

**Big orders (50 to 200 items), 270 instances.** The heuristic answers a 100
item order in 0.03 to 0.07 s and a 200 item order in 0.11 to 0.22 s. On the ecommerce class it uses 6.3 cartons on average for 100 items,
where no answer can use fewer than 5.2 (the lower bound). The gap to the
bound is 5% to 28% on every class but one. Class 4 shows about 95% because its
lower bound is weak (large items that cannot share a carton), not because
the packing is bad.

**Repair step.** On the 180 instances of 50 and 100 items, merging carton
pairs removed a carton on 24 of them (for example ecommerce, 50 items: 3.6
down to 3.3 cartons on average), with a mean extra 0.5 s.

**Stability rule.** Requiring every item to sit fully on something (no
overhang) costs about 10% more cartons: 3.35 instead of 3.05 per 40 item
order, fill 58.6% instead of 64.0%.

## Run it

```
pip install -r requirements.txt
python -m pytest -q                       # 64 tests (the JS parity tests need Node 18+)
python benchmarks/run.py                  # about 10 to 15 minutes on 4 threads, writes results/
python -m binpack3d items.csv --bin 60 40 40 --exact --png packed.png
```

`items.csv` has one item per line: `length,width,height`.

The demo is a static page: open `demo/index.html` through any web server,
for example `python -m http.server` in the repository folder, then go to
`/demo/`.

## Design choices

- **Why a heuristic and an exact model?** The problem is NP hard. CP-SAT is
  great up to about 40 items and then stalls; the heuristic is instant at any
  size. Running both on small cases measures exactly how much the heuristic
  loses, which is how you justify using it on big ones.
- **Why extreme points?** Trying every position is too slow, and placing only
  in corners of the carton wastes space. Extreme points (Crainic, Perboli and
  Tadei, 2008) are the corners that placed boxes create, which is a small
  set that still finds tight packings.
- **Why 4 sort orders?** Each order wins on some instances. Trying all four
  costs 4 times a few milliseconds and saved bins on every class.
- **Why CP-SAT and not a MIP with big M constraints?** No overlap between two
  boxes is a disjunction (left of, right of, in front, behind, above,
  below). CP-SAT handles that with `OnlyEnforceIf` directly, and its search
  copes with it much better than a big M linear relaxation.
- **Why LNS?** It spends exact solver time only where the heuristic did
  badly (two light cartons) instead of on the whole order.

`docs/HOW_IT_WORKS.md` walks through every part with the questions an
interviewer is likely to ask.

## Limits

No weights, fragility or load bearing limits, no item grouping, and only
axis aligned placement. The support rule is geometric only (area under the
item), not a physics check.
