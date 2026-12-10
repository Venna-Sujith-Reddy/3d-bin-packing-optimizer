# Benchmark results

Machine: x86_64, 4 CPU threads, Python 3.13.18.
Run date: 2026-12-10. CP-SAT time limit 20.0s per instance, 4 workers.

## A. Small instances: heuristic vs exact

| class | n | instances | proved optimal | heuristic optimal | extra bins (heuristic minus exact) | mean exact time (s) |
|---|---|---|---|---|---|---|
| 1 | 8 | 5 | 5 | 5 of 5 | 0 | 0.01 |
| 1 | 12 | 5 | 5 | 4 of 5 | 1 | 0.07 |
| 1 | 16 | 5 | 5 | 4 of 5 | 1 | 0.10 |
| 2 | 8 | 5 | 5 | 4 of 5 | 1 | 0.02 |
| 2 | 12 | 5 | 5 | 3 of 5 | 2 | 0.04 |
| 2 | 16 | 5 | 5 | 4 of 5 | 1 | 0.44 |
| 3 | 8 | 5 | 5 | 5 of 5 | 0 | 0.03 |
| 3 | 12 | 5 | 5 | 5 of 5 | 0 | 0.08 |
| 3 | 16 | 5 | 5 | 3 of 5 | 2 | 0.24 |
| 4 | 8 | 5 | 5 | 5 of 5 | 0 | 0.02 |
| 4 | 12 | 5 | 5 | 5 of 5 | 0 | 0.04 |
| 4 | 16 | 5 | 5 | 5 of 5 | 0 | 0.06 |
| 5 | 8 | 5 | 5 | 5 of 5 | 0 | 0.00 |
| 5 | 12 | 5 | 5 | 5 of 5 | 0 | 0.02 |
| 5 | 16 | 5 | 5 | 5 of 5 | 0 | 0.04 |
| 6 | 8 | 5 | 5 | 5 of 5 | 0 | 0.00 |
| 6 | 12 | 5 | 5 | 4 of 5 | 1 | 0.07 |
| 6 | 16 | 5 | 5 | 5 of 5 | 0 | 0.02 |
| 7 | 8 | 5 | 5 | 5 of 5 | 0 | 0.01 |
| 7 | 12 | 5 | 5 | 5 of 5 | 0 | 0.01 |
| 7 | 16 | 5 | 5 | 5 of 5 | 0 | 0.01 |
| 8 | 8 | 5 | 5 | 5 of 5 | 0 | 0.00 |
| 8 | 12 | 5 | 5 | 4 of 5 | 1 | 0.02 |
| 8 | 16 | 5 | 5 | 5 of 5 | 0 | 0.04 |
| ecommerce | 8 | 5 | 5 | 5 of 5 | 0 | 0.00 |
| ecommerce | 12 | 5 | 5 | 5 of 5 | 0 | 0.00 |
| ecommerce | 16 | 5 | 5 | 3 of 5 | 2 | 0.13 |

Overall: 135 of 135 proved optimal within the limit. The heuristic matched the optimum on 123 of those 135 (91%).

## A2. How far the exact model scales (30.0s limit)

| class | n | proved optimal | heuristic extra bins in total | mean exact time (s) |
|---|---|---|---|---|
| 1 | 20 | 3 of 3 | 1 | 0.5 |
| 1 | 30 | 3 of 3 | 2 | 9.0 |
| 1 | 40 | 2 of 3 | 2 | 25.7 |
| 1 | 50 | 0 of 3 | 2 | 30.1 |
| 8 | 20 | 3 of 3 | 0 | 0.1 |
| 8 | 30 | 3 of 3 | 0 | 2.7 |
| 8 | 40 | 3 of 3 | 1 | 3.9 |
| 8 | 50 | 2 of 3 | 1 | 11.7 |
| ecommerce | 20 | 3 of 3 | 1 | 0.0 |
| ecommerce | 30 | 3 of 3 | 2 | 0.3 |
| ecommerce | 40 | 3 of 3 | 1 | 0.7 |
| ecommerce | 50 | 2 of 3 | 1 | 10.3 |

## B. Large instances: heuristic vs lower bound

Gap = (bins - lower bound) / lower bound. The lower bound is weak on some classes, so the true gap to optimal is at most this.

LNS = after the heuristic, CP-SAT tries to merge pairs of bins (10 s budget, run for n up to 100).

| class | n | mean bins (sort by volume only) | mean bins (best of 4 sorts) | mean bins after LNS | mean lower bound | mean gap (best of 4) | mean fill | mean heuristic time (s) |
|---|---|---|---|---|---|---|---|---|
| 1 | 50 | 13.2 | 13.1 | 13.0 | 10.2 | 28.3% | 73.9% | 0.01 |
| 1 | 100 | 25.2 | 25.1 | 24.9 | 19.7 | 27.3% | 77.4% | 0.04 |
| 1 | 200 | 48.2 | 48.1 | not run | 38.7 | 24.2% | 79.7% | 0.15 |
| 2 | 50 | 12.4 | 12.2 | 11.9 | 9.6 | 27.2% | 74.9% | 0.01 |
| 2 | 100 | 23.6 | 23.2 | 23.1 | 18.7 | 23.9% | 78.8% | 0.04 |
| 2 | 200 | 46.6 | 46.5 | not run | 37.7 | 23.3% | 80.0% | 0.14 |
| 3 | 50 | 13.3 | 13.2 | 13.2 | 10.3 | 28.3% | 74.2% | 0.01 |
| 3 | 100 | 24.3 | 24.3 | 24.2 | 19.3 | 25.9% | 77.6% | 0.04 |
| 3 | 200 | 46.7 | 46.7 | not run | 37.9 | 23.2% | 80.2% | 0.15 |
| 4 | 50 | 31.3 | 31.1 | 31.1 | 15.8 | 97.2% | 49.2% | 0.01 |
| 4 | 100 | 60.7 | 60.7 | 60.7 | 31.1 | 95.6% | 50.6% | 0.04 |
| 4 | 200 | 120.4 | 120.3 | not run | 62.5 | 92.5% | 51.6% | 0.14 |
| 5 | 50 | 6.2 | 6.2 | 6.2 | 5.0 | 23.7% | 73.0% | 0.01 |
| 5 | 100 | 12.0 | 11.9 | 11.7 | 9.8 | 21.5% | 77.8% | 0.04 |
| 5 | 200 | 23.7 | 23.7 | not run | 19.6 | 20.8% | 81.0% | 0.13 |
| 6 | 50 | 11.6 | 11.4 | 11.2 | 9.8 | 15.7% | 83.0% | 0.01 |
| 6 | 100 | 19.7 | 19.7 | 19.7 | 17.7 | 11.2% | 87.9% | 0.03 |
| 6 | 200 | 36.2 | 36.2 | not run | 34.3 | 5.5% | 92.9% | 0.11 |
| 7 | 50 | 6.1 | 6.1 | 5.9 | 5.0 | 22.2% | 71.7% | 0.01 |
| 7 | 100 | 11.5 | 11.5 | 11.2 | 9.4 | 22.1% | 78.2% | 0.04 |
| 7 | 200 | 20.7 | 20.7 | not run | 18.0 | 14.7% | 85.9% | 0.13 |
| 8 | 50 | 8.6 | 8.6 | 8.5 | 6.8 | 26.9% | 72.1% | 0.01 |
| 8 | 100 | 15.5 | 15.5 | 15.4 | 12.8 | 20.9% | 79.6% | 0.04 |
| 8 | 200 | 29.3 | 29.3 | not run | 25.1 | 16.6% | 83.7% | 0.13 |
| ecommerce | 50 | 3.7 | 3.6 | 3.3 | 3.0 | 20.0% | 67.2% | 0.02 |
| ecommerce | 100 | 6.4 | 6.3 | 6.1 | 5.2 | 21.5% | 77.4% | 0.07 |
| ecommerce | 200 | 12.0 | 11.8 | not run | 10.2 | 15.6% | 83.0% | 0.22 |

LNS removed 24 bins in total across 180 instances (improved 24 of them). Mean LNS time 0.52 s.

## C. Cost of requiring full support (ecommerce class)

20 orders of 40 items. Mean cartons without the rule: 3.05, with every item fully supported: 3.35. Mean fill 64.0% vs 58.6%.
