# Look #33 dev run: market structure (HH/HL/LH/LL, H4 + H1) in the daily 09:30 score

Registration: reports/look33_registration.md. Run once, 2026-11-29. Holdout already used.

| | filled | expectancy | PF | max DD | R/day | windows |
|---|---|---|---|---|---|---|
| structure score (#33) | 1958 | -0.032R | 0.90 | 80.8R | -0.0318 | -0.8 -23.0 -14.1 -28.5 +3.1 |
| control: v1 score (bot now) | 1957 | -0.021R | 0.93 | 57.2R | -0.0210 | -6.5 -16.5 -11.1 -17.8 +10.2 |

With fees and slippage doubled: -0.071R.

| gate | pass | value |
|---|---|---|
| filled trades >= 200 | yes | 1958 |
| expectancy >= +0.10R | NO | -0.032R |
| max DD <= 25R | NO | 80.8R |
| 2x costs expectancy > 0 | NO | -0.071R |
| R/day > control (bot now) | NO | -0.0318 vs -0.0210 |
| >= 4/5 windows profitable | NO | -0.8 -23.0 -14.1 -28.5 +3.1 |

**Result: 1/6 gates. Adopted by the bot: no (does not beat the rule running now).**
