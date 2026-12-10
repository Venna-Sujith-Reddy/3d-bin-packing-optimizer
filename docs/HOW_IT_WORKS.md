# How it works, and what an interviewer will ask

This is the note to read before an interview. Every section ends with the
questions I expect and short answers.

## 1. The problem

You get a list of boxes (length, width, height) and a carton size. Put every
box in a carton so that no two boxes overlap and nothing sticks out, using as
few cartons as possible. Boxes stay axis aligned but may be turned, so each
box has up to 6 orientations.

It is NP hard: 1D bin packing is already NP hard, and 3D contains it as the
special case where two sides of every box equal the carton's. So there is no
known fast algorithm that is always optimal, and real systems use a fast
heuristic plus some way to judge how good its answer is.

**Q: Why not just solve it exactly?** Fine for 20 to 40 items (CP-SAT proves
optimal answers in seconds on my benchmarks). Past that, the search space
explodes and the solver hits its time limit, while the heuristic answers a
100 item order in about 0.05 s.

## 2. The heuristic: extreme point first fit decreasing

File: `binpack3d/heuristics.py`

1. Sort boxes biggest first. Big boxes are the hard ones to fit, so place
   them while the cartons are empty, and let the small ones fill gaps later.
2. For each box, go through open cartons in order (first fit). Inside a
   carton only try "extreme points": the corners that already placed boxes
   create, slid back towards the walls until they touch something.
3. At each point try each orientation. Accept the first spot that is inside
   the carton, overlaps nothing and (optionally) is fully supported.
4. Nothing fits: open a new carton.

Why extreme points: the set of possible positions is huge (every integer
coordinate). Almost all good packings have every box pushed against
something on its left, back and bottom sides, so only corners matter. That
cuts the candidates to a few per placed box.

Why project the corners: the corner right of a box may be floating in the
air or in front of a gap. Sliding it down and back finds the spot a person
would actually use.

Points are tried lowest first, then back to front, then left to right. That
fills a carton like you would by hand: bottom layer first.

The package runs four sort orders (volume, height, base area, longest side)
and keeps the best. That costs 4x time but often saves a carton.

**Q: Complexity?** For n boxes, each placed box adds up to 9 points, so a
carton holds O(n) points. Each try checks overlap against O(n) boxes. That
gives O(n^3) in the worst case with 6 orientations as a constant. In
practice it is fast because most boxes land in the first carton they try.

**Q: Why is first fit not best fit?** Best fit (choose the carton or point
that leaves the least waste) sometimes packs tighter but costs more per item.
I tried the simple version first and measured it before adding complexity.
Best fit with a merit function would be my next experiment.

## 3. The support rule

Real robots cannot place a box in mid air. With `min_support=1.0` a box is
only accepted if its whole base rests on the floor or on the tops of boxes
directly below. `support_ratio` in `geometry.py` sums the overlap between the
box's footprint and the tops of boxes ending exactly at its base height.

Measured cost: about 10% more cartons on the product-like orders (see
`results/summary.md`, part C). Useful talking point: a stricter physical
model costs packing density, and the business decides the trade off.

**Q: Is 100% support too strict?** Probably. Many systems accept 70% to 80%
support. The parameter is a number so you can test that.

## 4. The exact model

File: `binpack3d/exact.py`. Formulation from Chen, Lee and Shen (1995).

Variables: carton index per box, x/y/z position, one flag per orientation.
For each pair of boxes: a flag "different cartons" and six flags (left of,
right of, behind, in front, below, above). Constraint: at least one of those
seven is true. Each relation flag enforces a linear inequality, for example
"left of" means `x_i + dx_i <= x_j`.

The classic way to write this is big M:
`x_i + dx_i <= x_j + M * (1 - left_ij)`. Big M models have weak LP
relaxations, so branch and bound proves little. CP-SAT lets me write
`x_i + dx_i <= x_j` only enforced when `left_ij` is true, and its
propagation handles that much better.

Symmetry breaking: cartons are interchangeable, so the same packing appears
in many relabelled forms. I sort boxes and force box k into carton k or
lower. Without this the solver wastes most of its time on copies.

Warm start: the heuristic answer is passed as a hint and its carton count
is the upper bound. The lower bound (next section) is the floor. If the two
already match, the solver is skipped.

**Q: Why CP-SAT and not a MILP solver?** The model is mostly logic (pairs
of disjunctions) with a few linear constraints. CP-SAT combines SAT style
clause learning with LP, and it is strong on scheduling and packing models
like this. A MILP solver would need the big M version.

**Q: What breaks at 50 items?** 50 boxes give 1,225 pairs, each with 7
flags. The search space is too big to prove optimality in 30 s, even when
the solver has already found the best answer.

## 5. Lower bounds

File: `binpack3d/bounds.py`

- Volume bound: total box volume divided by carton volume, rounded up.
- Big box bound: two boxes each bigger than half a carton can never share
  one, so count them, then add the volume bound on whatever small boxes
  cannot fit in the space the big boxes leave.

These are simple and often loose (class 4 of the benchmark, where every box
is large, shows a big gap that is mostly the bound's fault). The exact runs
show the heuristic's true gap is much smaller than the bound suggests.

**Q: Better bounds?** Martello, Pisinger and Vigo (2000) give stronger
bounds that look at each dimension separately. Adding one would tighten the
reported gaps.

## 6. Large neighbourhood search (heuristic + exact)

File: `binpack3d/lns.py`

The exact model is slow on a whole order but fast on the 10 to 25 boxes that
sit in two cartons. So after the heuristic, take pairs of cartons whose boxes
could fit in one by volume and ask CP-SAT whether they actually do. If yes,
merge them. This is a small version of a common industry pattern: greedy
for the bulk, exact repair on small pieces.

It helps a little (see part B of the results), mostly on the product-like
orders. Honest reason it does not help more: the greedy pass already tried
to put those boxes into earlier cartons, so most pairs really do not merge.
Trying three cartons into two would be the next step.

## 7. Choosing the carton size

File: `binpack3d/carton.py`. Warehouses keep a short list of carton sizes.
For one order, try cartons from smallest volume up and take the first one
the heuristic packs everything into. Because the heuristic can fail on a
carton where an exact solver would succeed, the choice is safe but not
always minimal. That is the trade off to mention.

## 8. Testing

- Every packing in the tests goes through `validate()`, which checks: each
  box placed once, dimensions are one of its orientations, inside the
  carton, no overlap, support when required, no empty cartons.
- Small cases with known answers (8 unit cubes fill a 2x2x2 carton, the 9th
  needs a second one; a 1D case that needs exactly 2 bins).
- Random instances of every class: the heuristic is always legal and never
  below the lower bound.
- The browser demo runs a JavaScript port. `tests/test_js_parity.py` runs
  both on the same orders and requires identical placements.

## 9. Things I would do next

- Best fit placement with a merit function (residual space).
- Stronger lower bounds.
- Weight limits and "fragile on top" rules.
- Load stability beyond full support (centre of mass inside the support area).
- Online version: boxes arrive one by one on a conveyor and must be placed
  without seeing the rest of the order. That is closer to what a robot
  packing cell does.
