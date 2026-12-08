---
name: zwift-coach-app
description: Maintain and extend the Zwift Coach app itself, meaning the calendar page (index.html), the plan generator (build_plan.py), data.json, the FTP tests and fitness charts, the plan sync to Intervals.icu, repairing broken Zwift FIT files, and publishing to GitHub Pages. Use when the athlete wants to change how the page looks or works, change plan rules, add a chart, refresh published data, or fix a ride file. For coaching (what to ride, reschedule, review) use zwift-coach instead.
---

# Zwift Coach app

Work on the app that coaches one athlete: a static page, a plan generator, and a plan kept in Intervals.icu. Read [references/app-notes.md](references/app-notes.md) before the first change in a session. It holds the file map, data flow and the Intervals.icu tool quirks learned so far.

## Start

1. Find the project: the current folder if it has `athlete.json`, otherwise `gh repo clone complex-ping/zwift-coach` into a temporary folder. Work on a branch only if the athlete asks; they have been committing to `main`.
2. Read `athlete.json` (FTP, max HR, HR zones, weekly targets, ride days, 120-minute cap) and `git log --oneline -8`.
3. Preview the page locally: create `.claude/launch.json` (git-ignored) with a `python3 -m http.server 8765` entry and use `preview_start`. Never open `index.html` from disk: it needs `data.json` over HTTP.

## Tasks

### Change the page

- Edit `index.html` only. It is one file with inline CSS and JS, drawing from `data.json`. No live API calls, no keys, no framework.
- Keep the look: the makslesz calendar style (4 weeks on desktop, one week on mobile), dark gradient cards for charts, `Instrument Serif` headings, `Space Mono` labels.
- Keep the athlete's decisions: fitness/fatigue and form are two separate full-width cards, no summary text on the left, no live Intervals charts, no source names such as Zwift or ROUVY in legends.
- After each change check desktop and a 375 px width with `resize_window`: no horizontal scroll, labels not overlapping, no console errors. Reset with `preset: "desktop"`.
- The page is public. It may show workouts, power, HR and fitness data. Never add the athlete ID, email, outdoor ride names, GPS, weight or wellness details.

### Change the plan rules

1. Edit `WEEKS` and the helpers in `skills/zwift-coach/scripts/build_plan.py`. Edit by searching for text, never by line number: line numbers drift and a past slip changed the wrong week.
2. Rebuild and read the report:
   ```bash
   python3 -I skills/zwift-coach/scripts/build_plan.py --athlete athlete.json --out-events events.json --out-page data.json --actuals actuals.json --today YYYY-MM-DD
   ```
   Exit code 0, no `MISSES TARGET`, and every planned week inside 150-160 (Z2-3) and 15-20 (Z4-5): the report only checks the floor, so read the numbers. Targets are minutes by heart rate (Z2-3 = 124-147 bpm, Z4-5 = 148+), estimated by `hr_minutes`; every ride stays at or under 120 minutes, but 120 is a ceiling: weeks are sized to the targets (about 200-230 minutes), not filled. If the cap forces a cut, trim zone 2-3 before zone 4-5.
3. Sync Intervals.icu (see the quirks in the notes): compare `events.json` with `icu_get_calendar_events`, then update, move, delete or create so the calendar matches. Ask before deleting anything the athlete may have edited, and before moving more than a week of rides. Past dates are never touched.
4. Update `skills/zwift-coach/references/training-model.md` (block table) if the structure changed, then publish (below).

### Record a ridden workout or a new FTP test

1. Pull the activity with `icu_get_recent_activities`, `icu_get_activity_intervals`, `icu_get_hr_histogram`.
2. Add it to `actuals.json` (`rides`; `skipped` for a missed date; `tests` for ramp tests: power and HR at the end of each 1-minute step; `form` from `icu_get_fitness_chart`, with projected days). Only Zwift rides, only the fields listed in the coach skill.
3. For a new FTP: 75% of the best 60 s from `icu_get_best_efforts`, confirm with the athlete, then `icu_update_sport_settings` (ftp, indoor_ftp) and `athlete.json`. The last value in `hr_zones` sets max HR. Remind them to change Zwift too.
4. Rebuild with `--actuals`, then publish.

### Fix a broken Zwift file

`scripts/fit_tools.py` (standard library only):

```bash
python3 -I skills/zwift-coach-app/scripts/fit_tools.py inspect ride.fit
python3 -I skills/zwift-coach-app/scripts/fit_tools.py fix ride.fit ride-fixed.fit
python3 -I skills/zwift-coach-app/scripts/fit_tools.py fill ride-fixed.fit ride-filled.fit --lifts 1321,4283
```

- `fix` repairs a header data size of 0 and the checksum. It cannot restore missing records: Zwift has dropped about 10-minute blocks, and those seconds are not in the file.
- `fill` invents the missing seconds from the neighbouring records. Only do it if the athlete asks, and say it is a reconstruction in the activity description.
- The MCP cannot upload FIT files or push thousands of stream samples, so the athlete uploads the file in Intervals.icu. Delete the earlier import first or it is flagged as a duplicate.
- Intervals.icu may import the file as a Walk. Then use `icu_update_activity` with `activity_type: "VirtualRide"`, `trainer: true`, the plan's name and tags, and `fields: {"paired_event_id": <event id>, "icu_ftp": <ftp>}`. The pairing cannot be read back, so tell the athlete to check that the calendar entry shows as done.

### Publish

Commit and push to `main`: `data.json`, `index.html`, the scripts and docs. Never commit `events.json`, `actuals.json`, `.env` or `.claude/` (git-ignored). Commit messages end with the attribution line in the session's reminder. Then wait for Pages by content, not by a fixed delay:

```bash
for i in $(seq 1 20); do curl -s "https://complex-ping.github.io/zwift-coach/data.json?$RANDOM" | grep -q '"KEY_YOU_ADDED"' && { echo live; break; }; sleep 6; done
```

Use `./install.sh` to refresh the copy of the skills in `~/.claude`.

## Safety

- Never put an Intervals.icu API key in chat, a file, a URL or a commit. It is entered only through `connect-intervals.sh`.
- Confirm before changing FTP, HR zones or max HR in Intervals.icu, deleting events, or changing athlete decisions recorded in `athlete.json`.
- Report plainly what was verified and what was not: the sync and the pairing in Intervals.icu cannot be read back, and the HR-zone minutes are model estimates that run a few minutes high on VO2max days.
