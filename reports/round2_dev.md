# Round 2 dev report

Round 2, step 1 (PLAN.md section 9): G and H on the DEV walk-forward windows only. Holdout stays closed.
Pass: >=100 trades, >=3/4 windows profitable, expectancy >= 0.10R, expectancy with doubled costs > 0. Tie -> G.

- **A (reference)**: 135 trades | win 40.0% | exp -0.057R | exp 2x cost -0.224R | PF 0.91 | maxDD 25.4R | total -7.7R | max losing streak 10 | profitable windows 2/4 [-0.2, 0.8, -10.2, 1.9] | time exits 17% (exp +0.319R)
- **G**: 121 trades | win 38.0% | exp -0.100R | exp 2x cost -0.249R | PF 0.85 | maxDD 28.1R | total -12.1R | max losing streak 9 | profitable windows 2/4 [-2.5, 2.0, -12.6, 1.0] | time exits 18% (exp +0.326R)
- **H**: 111 trades | win 45.0% | exp -0.079R | exp 2x cost -0.177R | PF 0.84 | maxDD 15.2R | total -8.8R | max losing streak 6 | profitable windows 1/4 [-0.4, -4.1, -6.3, 2.0] | time exits 49% (exp +0.209R)

G: FAIL: windows<3/4, exp<0.10R, exp 2x<=0
H: FAIL: windows<3/4, exp<0.10R, exp 2x<=0

**Candidate: NONE -> record negative result, stop the H1 branch, holdout stays closed**
