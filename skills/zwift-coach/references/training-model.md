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

**Weekly targets are measured in these HR zones**, not power zones, and are a range, not just a floor (athlete, 2026-12-08): 150-160 minutes with HR 124-147 (Z2-3) and 15-20 minutes with HR 148+ (Z4-5). Do not plan above the range. `build_plan.py` estimates them with an HR response model (`hr_minutes`), fitted to the athlete's Nov 2026 rides and checked against the Dec 1 ramp test (model 7.7 / 5.9 min, actual 7.8 / 6.5). It runs a few minutes high on VO2max days.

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

Rides are Tuesday and Saturday (gym Mon/Wed/Fri), at most 120 minutes each. 120 is a ceiling, not a goal: `build_plan.py` sizes each week's zone 2 so the estimate lands near 160 minutes in Z2-3 (the target is 150), which makes weeks of about 200-230 minutes. A week cannot fit in much less: 150 minutes in Z2-3 plus 15 in Z4-5 plus warmups and rests is about 190 minutes.

- **Tuesday:** VO2max reps (4-5 minutes at 106-112% FTP) plus zone 2. These give most of the Z4-5 time (about 20-27 estimated minutes).
- **Saturday:** tempo at 76-78% FTP (HR mostly 136-147, so it counts as Z2-3, with some drift into Z4) plus zone 2.

No recovery weeks (athlete's choice). Every week must meet both HR-zone targets. Watch form and fatigue instead, and use the Adjust load table in SKILL.md.

## Progression

Change one variable at a time, in this order: complete all reps, add time in zone (reps or minutes), then add 2-3% intensity.

## Current block

VO2max sessions are 4×4 from Dec 15 (athlete's choice on 2026-12-08, after 5×4 gave 22 minutes in Z4-5 against a 15-minute target). Progress by power, not reps. Completed rides count with their recorded HR minutes (`plan.done_hr` in `athlete.json`), and the rest of that week is sized from them.

| Week of | Tuesday | Saturday |
|---|---|---|
| Nov 30 | Ramp test (done) | Sweet spot 1×15 at 88% + endurance (done: 31 min Z4-5) |
| Dec 7 | VO2max 5×4 at 106% (done: 22 min Z4-5) | Tempo 2×20 at 76% |
| Dec 14 | VO2max 4×4 at 108% | Tempo 2×20 at 76% |
| Dec 21 | VO2max 4×4 at 108% | Tempo 3×15 at 76% |
| Dec 28 | VO2max 4×4 at 110% | Tempo 2×20 at 76% |
| Jan 4 | VO2max 4×4 at 110% | Tempo 3×15 at 76% |
| Jan 11 | VO2max 4×4 at 110% | Tempo 2×25 at 76% |
| Jan 18 | VO2max 4×4 at 112% | Tempo 3×15 at 76% |
| Jan 25 | VO2max 4×4 at 112% | Tempo 2×20 at 76% |
| Feb 1 | Ramp test + 45 min easy | Tempo 2×12 at 78% |

The HR model matched the Dec 8 ride closely (57.5 / 21.5 estimated, 56 / 21.6 recorded) but missed Dec 5 by a wide margin (13 estimated, 31 recorded in Z4-5, on a hilly route). Refitting to include it made the other rides worse, so the model was left unchanged. Watch the next tempo rides.

Z4-5 comes from the Tuesday session alone; keep Saturday tempo at 76% FTP or lower so it adds none. Planned weeks estimate 154-159 minutes in Z2-3 and 17-19 in Z4-5.
