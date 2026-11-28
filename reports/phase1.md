# Phase 1 report (dev only: 2023-11-28 -> 2025-11-28)

Phase 1: walk-forward of configs A-F on the DEV set only (2023-11-28 -> 2025-11-28). Holdout data is cut off before anything runs.

Selection rule (fixed before the first run):
  test span = 4 windows of 3 months (dev months 13-24), each preceded by 12 months.
  eligible  = net R > 0 in >= 3 of 4 test windows AND expectancy with doubled costs > 0.
  candidate = eligible config with the highest net expectancy on the test span; none eligible -> no candidate (stop per PLAN).
  Diagnostics: walk-forward selection (pick best-in-train per window), random-entry baseline (p95), weekly block bootstrap.

M1 quality: 2023-11-27 00:00:00+00:00 -> 2025-11-27 23:59:00+00:00 | bars 1054080/1054080 | missing 0 | duplicates 0 | invalid 0 | first gaps []
Funding records: 2550 (2023-08-01 -> 2025-11-27)

## Test span (dev months 13-24), per config
- **A**: 135 trades | win 40.0% | exp -0.057R | exp 2x cost -0.224R | PF 0.91 | maxDD 25.4R | total -7.7R | max losing streak 10 | profitable windows 2/4 [-0.2, 0.8, -10.2, 1.9]
- **B**: 92 trades | win 38.0% | exp -0.062R | exp 2x cost -0.214R | PF 0.91 | maxDD 17.3R | total -5.7R | max losing streak 7 | profitable windows 1/4 [0.7, -0.7, -4.4, -1.2]
- **C**: 82 trades | win 42.7% | exp +0.075R | exp 2x cost -0.083R | PF 1.13 | maxDD 15.2R | total +6.2R | max losing streak 8 | profitable windows 3/4 [4.6, 9.9, -8.7, 0.3]
- **D**: 106 trades | win 41.5% | exp -0.036R | exp 2x cost -0.201R | PF 0.94 | maxDD 18.9R | total -3.8R | max losing streak 10 | profitable windows 2/4 [0.4, 2.4, -3.1, -3.6]
- **E**: 60 trades | win 41.7% | exp +0.080R | exp 2x cost -0.066R | PF 1.13 | maxDD 11.3R | total +4.8R | max losing streak 6 | profitable windows 2/4 [4.2, 7.0, -6.0, -0.4]
- **F**: 187 trades | win 38.5% | exp -0.071R | exp 2x cost -0.242R | PF 0.89 | maxDD 27.1R | total -13.3R | max losing streak 9 | profitable windows 2/4 [0.8, 2.4, -10.3, -6.3]

Walk-forward selection (best train config per window: ['D', 'B', 'D', 'D']): 103 trades | win 38.8% | exp -0.068R | exp 2x cost -0.233R | PF 0.90 | maxDD 22.0R | total -7.0R | max losing streak 10

## Selection
eligible: none -> candidate: **NONE (stop per PLAN)**

## Diagnostics (test span)
- A: random-entry mean -0.141R, p95 +0.037R, config beats 78.9% of random runs | weekly bootstrap 90% CI of exp [-0.267, +0.160]R | exp by cost tercile {'low cost': 0.093, 'mid cost': -0.099, 'high cost': -0.165}
- B: random-entry mean -0.116R, p95 +0.101R, config beats 66.7% of random runs | weekly bootstrap 90% CI of exp [-0.319, +0.204]R | exp by cost tercile {'low cost': 0.006, 'mid cost': 0.029, 'high cost': -0.217}
- C: random-entry mean -0.162R, p95 +0.048R, config beats 97.7% of random runs | weekly bootstrap 90% CI of exp [-0.194, +0.330]R | exp by cost tercile {'low cost': 0.334, 'mid cost': -0.281, 'high cost': 0.163}
- D: random-entry mean -0.175R, p95 +0.019R, config beats 87.2% of random runs | weekly bootstrap 90% CI of exp [-0.267, +0.218]R | exp by cost tercile {'low cost': 0.102, 'mid cost': -0.069, 'high cost': -0.146}
- E: random-entry mean -0.146R, p95 +0.127R, config beats 91.4% of random runs | weekly bootstrap 90% CI of exp [-0.230, +0.374]R | exp by cost tercile {'low cost': 0.204, 'mid cost': -0.125, 'high cost': 0.162}
- F: random-entry mean -0.181R, p95 -0.033R, config beats 88.3% of random runs | weekly bootstrap 90% CI of exp [-0.229, +0.099]R | exp by cost tercile {'low cost': -0.053, 'mid cost': -0.039, 'high cost': -0.122}
