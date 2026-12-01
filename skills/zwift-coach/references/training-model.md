# Training model

## Zones

Power zones are the Coggan % of FTP values, which match the Intervals.icu defaults. Use the athlete's configured zones if they differ.

| Zone | % FTP | Use |
|---|---|---|
| Z1 Recovery | up to 55 | Between intervals, cooldown |
| Z2 Endurance | 56-75 | Aerobic base, the bulk of weekly time |
| Z3 Tempo | 76-90 | Sweet spot sits at the top of this zone |
| Z4 Threshold | 91-105 | Sustained FTP work |
| Z5 VO2max | 106-120 | 3-8 minute efforts |
| Z6 Anaerobic | 121-150 | Short efforts, not a focus of this plan |

Heart-rate zones (HR reserve method, max 172, resting 51; set in Intervals.icu on 2026-12-01):

| Zone | bpm |
|---|---|
| Z2 | 124-135 |
| Z3 | 136-147 |
| Z4 | 148-159 |
| Z5 | 160-172 |

**Weekly targets are measured in these HR zones**, not power zones: at least 150 minutes with HR 124-147 (Z2-3) and at least 15 minutes with HR 148+ (Z4-5). `build_plan.py` estimates them with an HR response model (`hr_minutes`), fitted to the athlete's Nov 2026 rides and checked against the Dec 1 ramp test (model 7.7 / 5.9 min, actual 7.8 / 6.5). It runs a few minutes high on VO2max days.

Power sets the target. HR is a cross-check, using max HR rather than an assumed threshold HR:

- Zone 2 should stay near or below about 77% of max HR.
- VO2max reps should reach about 90% of max HR by the end of the set.

A ramp test can overstate FTP for riders with a strong anaerobic capacity. If threshold sets feel impossible, trust that signal and retarget.

## Athlete notes (December 2026)

- FTP is 135 W (ramp test 2026-12-01: best minute 180 W, 75% = 135 W; Zwift reported 136). It was 125 W on 2026-09-30. At the same power, HR was 4-10 bpm lower on Dec 1 than on Sep 30 (120 W: 143 against 153 bpm).
- Max HR 172 (peak in the Dec 1 test).
- Where HR lands, from Oct-Dec rides: steady 75-90 W gives Z2 (about 125-135 bpm); 95-115 W gives Z3; 125 W and above reaches Z4 (the ramp test crossed 148 bpm at 126 W). HR lags power by about 1 minute, so 4-minute reps at about 108% FTP spend roughly 2.5 minutes in Z4-5 each, and 3-minute reps far less.
- Sweet spot at about 88-90% FTP drifts into Z4 after 10-12 minutes: a 3×12 ride at 112 W (then 90% of 125 W) logged 27 minutes in Z4-5.
- Rest between reps at 55-60% FTP keeps HR at 129-135 bpm, which counts as Z2.
- After a hard day, HR runs 5-8 bpm higher at the same power. Endurance is written at 60% FTP (81 W at 135 W FTP) with 70% lifts; the athlete rode the old 65% of 125 W (81 W) comfortably, so the watts are unchanged.
- Daily limit: 120 minutes per ride. If time is short, trim Z2-3 first, never Z4-5. A ramp-test day cannot reach 150 Z2-3 minutes on its own, so that week is allowed to fall short (phase "Capped").
- Ramp tests copy Zwift's FTP Ramp Test [Lite]: +10 W every minute from 60 W, with the percentages fixed at 135 W so tests compare like for like. Ramp test days add an easy zone 2 tail to bank Z2-3 time.
- Outdoor rides from August and September have no training load in Intervals.icu, so CTL understates aerobic history.

## Weekly structure

Rides are Tuesday and Saturday (gym Mon/Wed/Fri). Two rides a week, each at most 120 minutes:

- **Tuesday:** VO2max reps (4-5 minutes at 106-112% FTP) plus zone 2.
- **Saturday:** sweet spot or threshold (88-92% FTP) plus zone 2.

No recovery weeks (athlete's choice). Every week must meet both HR-zone targets. Watch form and fatigue instead, and use the Adjust load table in SKILL.md.

## Progression

Change one variable at a time, in this order: complete all reps, add time in zone (reps or minutes), then add 2-3% intensity.

## Current block

| Week of | Tuesday | Saturday |
|---|---|---|
| Nov 30 | Ramp test (done) | Sweet spot 1×15 + endurance, 120 min |
| Dec 7 | VO2max 5×4 at 108% | Sweet spot 2×15 at 88% |
| Dec 14 | VO2max 5×4 at 110% | Sweet spot 3×12 at 88% |
| Dec 21 | VO2max 6×4 at 108% | Sweet spot 2×20 at 88% |
| Dec 28 | VO2max 5×4 at 108% | Sweet spot 2×15 at 90% |
| Jan 4 | VO2max 5×5 at 106% | Sweet spot 3×12 at 90% |
| Jan 11 | VO2max 6×4 at 110% | Sweet spot 2×20 at 90% |
| Jan 18 | VO2max 5×5 at 108% | Sweet spot 3×15 at 88% |
| Jan 25 | VO2max 6×4 at 112% | Threshold 2×20 at 92% |
| Feb 1 | Ramp test + 80 min easy | Sweet spot 2×12 at 88% |

Every ride is filled with zone 2 up to 120 minutes. Estimated weekly minutes: Z2-3 158-183, Z4-5 28-70.
