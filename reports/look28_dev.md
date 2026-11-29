# Look #28 dev run: limit entry for the daily 09:30 rule (H4, TP 1.5R, close 23:30 VN)

Registration: reports/look28_registration.md. Run once, 2026-11-29. Holdout untouched.

Days: 1989; filled 1957 (98%); exits TP 9%, SL 19%, 23:30 73%.
Control (market entry) on the same days: -0.046R/day; on the days the limit did not fill: +0.014R (n=32).

| gate | pass | value |
|---|---|---|
| filled trades >= 200 | yes | 1957 |
| expectancy >= +0.10R | NO | -0.021R |
| max DD <= 25R | NO | 57.2R |
| 2x costs expectancy > 0 | NO | -0.060R |
| R/day > control (market entry) | yes | -0.0210 vs -0.0463 |
| >= 4/5 windows profitable | NO | -6.5 -16.5 -11.1 -17.8 +10.2 |

**Result: FAIL — market entry kept** (2/6 gates).
