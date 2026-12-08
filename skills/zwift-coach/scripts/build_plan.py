#!/usr/bin/env python3
"""Build the training block: Intervals.icu events, the calendar page data, and a target report.

Targets are % of FTP, so workouts rescale when FTP changes.

  build_plan.py --athlete athlete.json --out-events events.json --out-page data.json
  build_plan.py ... --actuals actuals.json   # merge ridden workouts and CTL/ATL into the page
  build_plan.py ... --today 2026-11-03       # drop dates already past from events.json
"""

import argparse
import json
import sys
from datetime import date, datetime, timedelta, timezone

DAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
ZONE_TOPS = [55, 75, 90, 105, 120, 150]  # Coggan power zones, % FTP


def steady(minutes, pct):
    return {"sec": minutes * 60, "from": pct, "to": pct}


def ramp(minutes, start, end):
    return {"sec": minutes * 60, "from": start, "to": end}


def section(title, steps, repeat=1):
    return {"title": title, "repeat": repeat, "steps": steps}


def warmup():
    return section("Warmup", [ramp(10, 50, 70), steady(2, 85), steady(3, 60)])


def cooldown(endurance_minutes):
    steps = [steady(endurance_minutes, 65)] if endurance_minutes else []
    return section("Cooldown", steps + [ramp(5, 60, 45)])


def vo2(reps, minutes, pct, tail, rest_pct=55):
    return {
        "name": f"VO2max {reps}×{minutes}",
        "type": "vo2max",
        "notes": (
            f"{reps} × {minutes} min at {pct}% FTP with equal easy spinning between. "
            "Hard but even: the last rep should match the first, with HR reaching about 158+ bpm by the end. "
            "If you cannot hold a rep, drop 3% for the rest of the set instead of stopping."
        ),
        "sections": [
            warmup(),
            section("Main Set", [steady(minutes, pct), steady(minutes, rest_pct)], reps),
            cooldown(tail),
        ],
    }


def threshold(reps, minutes, pct, rest, tail, rest_pct=55):
    label = "Tempo" if pct <= 82 else "Sweet Spot" if pct <= 90 else "Threshold"
    return {
        "name": f"{label} {reps}×{minutes}",
        "type": "sweet-spot" if pct <= 90 else "threshold",
        "notes": (
            f"{reps} × {minutes} min at {pct}% FTP. Comfortably hard: full sentences are a struggle, "
            "but you could keep going. This is the main FTP builder, so keep the power steady."
        ),
        "sections": [
            warmup(),
            section("Main Set", [steady(minutes, pct), steady(rest, rest_pct)], reps),
            cooldown(tail),
        ],
    }


def endurance(blocks):
    minutes = blocks * 15 + 15
    return {
        "name": f"Endurance {minutes}",
        "type": "endurance",
        "notes": (
            "Steady zone 2 with short tempo lifts to stay engaged. Conversational throughout, "
            "and HR should stay near or below 135 bpm outside the lifts. Ease off if it drifts higher."
        ),
        "sections": [
            section("Warmup", [ramp(10, 50, 65)]),
            section("Main Set", [steady(12, 65), steady(3, 74)], blocks),
            section("Cooldown", [ramp(5, 60, 45)]),
        ],
    }


def vo2_long(reps, minutes, pct, blocks, tail=0, rest_pct=55):
    """VO2max set plus endurance in one ride, for weeks with fewer riding days."""
    workout = vo2(reps, minutes, pct, tail, rest_pct)
    workout["name"] += " + Endurance"
    workout["notes"] += " Then settle into steady zone 2. Short on time? Cut the endurance, not the main set."
    workout["sections"].insert(2, section("Endurance", [steady(12, 65), steady(3, 74)], blocks))
    return workout


def on(workout, day):
    """Pin a workout to a weekday, overriding its slot's usual day."""
    workout["day"] = day
    return workout


def sweet_long(reps, minutes, pct, blocks, rest_pct=55):
    """Sweet spot blocks, then steady zone 2 with tempo lifts, for a two-ride week."""
    workout = threshold(reps, minutes, pct, 4, 0, rest_pct)
    workout["name"] += " + Endurance"
    workout["notes"] += " Then settle into steady zone 2. Short on time? Cut the endurance, not the " + ("sweet spot." if pct <= 90 else "intervals.")
    workout["sections"].insert(2, section("Endurance", [steady(12, 65), steady(3, 74)], blocks))
    return workout


def easy_endurance(minutes, day):
    """Flat zone 2 with no lifts, for a low-recovery day. day overrides the slot's usual weekday."""
    return {
        "name": f"Easy Endurance {minutes + 15}",
        "type": "endurance",
        "day": day,
        "notes": (
            "Low recovery, so keep this truly easy: steady zone 2 with no surges, conversational throughout. "
            "HR should stay near or below 135 bpm. If it won't, or your legs stay heavy, ease to 60% FTP or finish early. "
            "Saturday's intervals matter more than these minutes."
        ),
        "sections": [
            section("Warmup", [ramp(10, 50, 65)]),
            section("Main Set", [steady(minutes, 65)]),
            section("Cooldown", [ramp(5, 60, 45)]),
        ],
    }


def openers(reps, minutes, pct, tail):
    return {
        "name": f"Recovery Threshold {reps}×{minutes}",
        "type": "threshold",
        "notes": (
            "Lighter week. Controlled threshold work keeps your zone 4-5 minutes on target without "
            "digging a hole. Stop feeling fresh."
        ),
        "sections": [
            warmup(),
            section("Main Set", [steady(minutes, pct), steady(3, 55)], reps),
            cooldown(tail),
        ],
    }


def recovery(blocks):
    workout = endurance(blocks)
    workout["name"] = f"Easy Endurance {blocks * 15 + 15}"
    workout["notes"] = "Lighter week. Easy and relaxed: finish wanting more."
    return workout


def ramp_test(tail=0):
    # Same protocol as Zwift's FTP Ramp Test [Lite]: +10 W every minute from 60 W, so tests compare like for like.
    # Percentages are fixed at the 135 W FTP of 2026-12-01; they are not meant to rescale.
    climb = [steady(1, round(w / 1.35)) for w in range(60, 221, 10)]
    return {
        "name": "Ramp Test",
        "type": "test",
        "notes": (
            "Come in rested and ride to failure. New FTP = 75% of your best 1-minute power. "
            "Zwift's built-in Ramp Test works too. Update FTP in both Zwift and Intervals.icu afterwards, "
            "or workout targets will differ between them. Stop immediately if you feel unwell."
        ),
        "sections": [
            section("Warmup", [ramp(5, 45, 65), steady(3, 65)]),
            section("Ramp to failure", climb),
            section("Cooldown", [steady(10, 50)] + ([steady(tail, 65)] if tail else [])),
        ],
    }


def flat_steps(workout):
    return [st for sec in workout["sections"] for _ in range(sec["repeat"]) for st in sec["steps"]]


def percent_samples(workout):
    for st in flat_steps(workout):
        for i in range(st["sec"]):
            yield st["from"] + (st["to"] - st["from"]) * i / st["sec"]



MAX_RIDE_MIN = 120  # hard cap per day; if time is short, trim Z2-3 before Z4-5

# HR response model, fitted to the athlete's Nov 2026 Zwift rides (see references/training-model.md).
# Steady-state HR at a power, a first-order lag toward it, and a slow upward drift in long rides.
HR_CURVE = [(0, 80), (50, 100), (75, 119), (90, 129), (112, 141), (134, 155), (170, 175)]
HR_TAU = 55.0       # seconds
HR_DRIFT = 0.32     # bpm per minute of riding
HR_DRIFT_CAP = 11.6  # bpm
Z23_LOW, Z45_LOW = 124, 148  # athlete's HR zones: Z2-3 = 124-147 bpm, Z4-5 = 148+ bpm


def hr_minutes(workout, ftp):
    """Estimated minutes with HR in zones 2-3 and 4-5. Rough: within about 4 minutes per ride."""
    def steady_hr(p):
        for (x0, y0), (x1, y1) in zip(HR_CURVE, HR_CURVE[1:]):
            if p <= x1:
                return y0 + (y1 - y0) * (max(p, x0) - x0) / (x1 - x0)
        return HR_CURVE[-1][1]
    hr, z23, z45, t = 95.0, 0, 0, 0
    for pct in percent_samples(workout):
        watts = pct * ftp / 100
        hr += (steady_hr(watts) + min(HR_DRIFT * t / 60, HR_DRIFT_CAP) - hr) / HR_TAU
        t += 1
        if hr >= Z45_LOW:
            z45 += 1
        elif hr >= Z23_LOW:
            z23 += 1
    return round(z23 / 60, 1), round(z45 / 60, 1)


def total_minutes(workout):
    return sum(st["sec"] for st in flat_steps(workout)) / 60


def fill_minutes(workout, minutes, base=60, lift=70):
    """Add zone 2 endurance (with short tempo lifts) before the cooldown."""
    blocks, rest = divmod(max(int(minutes), 0), 15)
    secs = []
    if blocks:
        secs.append(section("Endurance", [steady(12, base), steady(3, lift)], blocks))
    if rest >= 5:
        secs.append(section("Endurance", [steady(rest, base)]))
    if secs:
        if "Endurance" not in workout["name"]:
            workout["name"] += " + Endurance"
        workout["sections"][-1:-1] = secs
    return workout


def sized(workout):
    """Mark a workout whose endurance time is chosen per week to land on the weekly Z2-3 target."""
    workout["sized"] = True
    return workout


Z23_AIM = 160  # estimated minutes; the model runs a few minutes high on VO2max days, and the target is 150
SAT_SHARE = 0.6


def size_week(workouts, ftp, cap=MAX_RIDE_MIN, aim=Z23_AIM, banked=0):
    """Add endurance to the flagged workouts of one week: just enough for the Z2-3 aim, never past the cap."""
    todo = [w for w in workouts if w.get("sized")]
    fixed = [w for w in workouts if not w.get("sized")]
    if not todo:
        return
    have = banked + sum(hr_minutes(w, ftp)[0] for w in workouts)
    need = max(0, aim - have)
    room = [max(0, int(cap - total_minutes(w))) for w in todo]
    share = [SAT_SHARE if i == len(todo) - 1 else (1 - SAT_SHARE) / max(1, len(todo) - 1) for i in range(len(todo))]
    add = [min(room[i], int(round(need * share[i] / 5)) * 5) for i in range(len(todo))]
    # hand what one ride cannot take to the others, then top up in 5-minute steps while short
    for _ in range(40):
        got = sum(hr_minutes(fill_minutes(copy_workout(w), add[i]), ftp)[0] for i, w in enumerate(todo)) \
            + sum(hr_minutes(w, ftp)[0] for w in fixed)
        if got + banked >= aim:
            break
        grown = False
        for i in sorted(range(len(todo)), key=lambda k: -share[k]):
            if add[i] + 5 <= room[i]:
                add[i] += 5; grown = True; break
        if not grown:
            break
    for i, w in enumerate(todo):
        fill_minutes(w, add[i])
        w.pop("sized", None)


def copy_workout(w):
    import copy
    return copy.deepcopy(w)


# One row per training week, Monday first: (phase, key day, threshold day, endurance day).
WEEKS = [
    ("Build 1", easy_endurance(60, "thu"), vo2(5, 3, 108, 10), None),
    ("Build 1", None, vo2_long(5, 4, 108, 3), endurance(6)),
    ("Build 1", on(vo2_long(5, 4, 108, 2), "tue"), None, on(sweet_long(3, 12, 90, 4), "sun")),
    ("Build 1", on(vo2_long(5, 4, 108, 2, 0, 60), "thu"), None, on(sweet_long(3, 15, 90, 3, 60), "sat")),
    ("Capped", on(ramp_test(), "tue"), None, on(sized(threshold(1, 15, 88, 4, 0, 60)), "sat")),
    ("Build 1", on(sized(vo2(5, 4, 106, 0, 60)), "tue"), None, on(sized(threshold(2, 20, 76, 4, 0, 60)), "sat")),
    ("Build 1", on(sized(vo2(4, 4, 108, 0, 60)), "tue"), None, on(sized(threshold(2, 20, 78, 4, 0, 60)), "sat")),
    ("Build 1", on(sized(vo2(4, 4, 108, 0, 60)), "tue"), None, on(sized(threshold(3, 15, 76, 4, 0, 60)), "sat")),
    ("Build 1", on(sized(vo2(4, 4, 110, 0, 60)), "tue"), None, on(sized(threshold(2, 20, 78, 4, 0, 60)), "sat")),
    ("Build 2", on(sized(vo2(4, 4, 110, 0, 60)), "tue"), None, on(sized(threshold(3, 15, 76, 4, 0, 60)), "sat")),
    ("Build 2", on(sized(vo2(4, 4, 110, 0, 60)), "tue"), None, on(sized(threshold(2, 25, 76, 4, 0, 60)), "sat")),
    ("Build 2", on(sized(vo2(4, 4, 112, 0, 60)), "tue"), None, on(sized(threshold(3, 15, 78, 4, 0, 60)), "sat")),
    ("Build 2", on(sized(vo2(4, 4, 112, 0, 60)), "tue"), None, on(sized(threshold(2, 20, 78, 4, 0, 60)), "sat")),
    ("Test", on(sized(ramp_test()), "tue"), None, on(sized(threshold(2, 12, 78, 4, 0, 60)), "sat")),
]

SLOTS = ("key", "threshold", "endurance")


def fmt_duration(sec):
    return f"{sec // 60}m" if sec % 60 == 0 else f"{sec // 60}m{sec % 60}s"


def to_intervals_text(workout):
    """Render as Intervals.icu workout syntax, the format it parses and syncs to Zwift."""
    lines = []
    for sec in workout["sections"]:
        lines.append(f"{sec['title']} {sec['repeat']}x" if sec["repeat"] > 1 else sec["title"])
        for st in sec["steps"]:
            dur = fmt_duration(st["sec"])
            if st["from"] == st["to"]:
                lines.append(f"- {dur} {st['from']}%")
            else:
                lines.append(f"- {dur} ramp {st['from']}%-{st['to']}%")
        lines.append("")
    return "\n".join(lines).strip()


def zone_of(pct):
    for i, top in enumerate(ZONE_TOPS):
        if pct <= top:
            return i + 1
    return 7


def metrics(workout, ftp=None):
    secs = [0] * 8
    total = 0
    fourth = 0.0
    for pct in percent_samples(workout):
        secs[zone_of(pct)] += 1
        total += 1
        fourth += (pct / 100) ** 4
    intensity = (fourth / total) ** 0.25
    return {
        "minutes": round(total / 60),
        "tss": round(total / 3600 * intensity**2 * 100),
        "z23": round((secs[2] + secs[3]) / 60, 1),
        "z45": round((secs[4] + secs[5]) / 60, 1),
        **({"z23": hr_minutes(workout, ftp)[0], "z45": hr_minutes(workout, ftp)[1]} if ftp else {}),
    }


def build(athlete):
    first_monday = date.fromisoformat(athlete["plan"]["first_monday"])
    end = date.fromisoformat(athlete["plan"]["end"])
    offsets = {slot: DAYS.index(athlete["ride_days"][slot]) for slot in SLOTS}
    workouts, weeks = [], []
    for w, (phase, *slots) in enumerate(WEEKS):
        monday = first_monday + timedelta(weeks=w)
        done = athlete["plan"].get("done_hr", {})
        dates = {id(x): (monday + timedelta(days=DAYS.index(x["day"]))).isoformat() for x in slots if x and "day" in x}
        banked = sum(done[d][0] for d in dates.values() if d in done)
        size_week([x for x in slots if x is not None and dates.get(id(x)) not in done], athlete.get("ftp", 135), banked=banked)
        rides = []
        for slot, workout in zip(SLOTS, slots):
            if workout is None:
                continue
            offset = DAYS.index(workout["day"]) if "day" in workout else offsets[slot]
            day = monday + timedelta(days=offset)
            if day > end:
                continue
            ride = {"date": day.isoformat(), "phase": phase, "workout": workout, **metrics(workout, athlete.get("ftp") if athlete.get("hr_zone_targets") else None)}
            if day.isoformat() in done:
                ride["z23"], ride["z45"] = done[day.isoformat()]
            rides.append(ride)
        workouts.extend(rides)
        weeks.append({
            "monday": monday.isoformat(),
            "phase": phase,
            "z23": round(sum(r["z23"] for r in rides)),
            "z45": round(sum(r["z45"] for r in rides)),
            "minutes": sum(r["minutes"] for r in rides),
            "tss": sum(r["tss"] for r in rides),
        })
    workouts.sort(key=lambda r: r["date"])
    return workouts, weeks


def report(weeks, targets, credit, since=None):
    print(f"{'week of':<12}{'phase':<10}{'min':>5}{'TSS':>5}{'Z2-3':>6}{'Z4-5':>6}  status")
    missed_hard = False
    for wk in weeks:
        wk["z23"] += credit.get(wk["monday"], 0)
        if since and wk["monday"] < since:
            continue
        z23_ok = wk["z23"] >= targets["z2_z3_min"]
        z45_ok = wk["z45"] >= targets["z4_z5_min"]
        if z23_ok and z45_ok:
            status = "on target"
        elif wk["phase"] == "Capped":
            status = "Z2-3 limited by the 2 h/day cap"
        else:
            status = "MISSES TARGET"
            missed_hard = True
        print(f"{wk['monday']:<12}{wk['phase']:<10}{wk['minutes']:>5}{wk['tss']:>5}{wk['z23']:>6}{wk['z45']:>6}  {status}")
    return not missed_hard


def to_event(ride):
    workout = ride["workout"]
    return {
        "start_date_local": f"{ride['date']}T00:00:00",
        "name": workout["name"],
        "category": "WORKOUT",
        "event_type": "VirtualRide",
        "description": f"{workout['notes']}\n\n{to_intervals_text(workout)}",
        "duration_seconds": ride["minutes"] * 60,
        "training_load": ride["tss"],
        "tags": ["indoor", "zwift-coach", workout["type"]],
    }


def to_page_steps(workout, ftp):
    """Steps as [seconds, watts]. The calendar draws flat bars, so ramps become one bar per minute."""
    bars = []
    for st in flat_steps(workout):
        slices = 1 if st["from"] == st["to"] else max(1, st["sec"] // 60)
        for i in range(slices):
            pct = st["from"] + (st["to"] - st["from"]) * (i + 0.5) / slices
            bars.append([st["sec"] // slices, round(pct * ftp / 100)])
    return bars


def page_target(workout, ftp):
    main = next(sec for sec in workout["sections"] if sec["title"] == "Main Set") if workout["type"] != "test" else None
    if not main:
        return "Ride to failure"
    watts = round(main["steps"][0]["from"] * ftp / 100)
    return f"{watts} W" if workout["type"] != "endurance" else f"{round(65 * ftp / 100)} W + lifts"


def to_page_event(ride, ftp):
    workout = ride["workout"]
    return {
        "id": f"p_{ride['date']}",
        "date": ride["date"],
        "name": workout["name"],
        "type": workout["type"],
        "status": "planned",
        "minutes": ride["minutes"],
        "tss": ride["tss"],
        "watts": page_target(workout, ftp),
        "notes": workout["notes"],
        "steps": to_page_steps(workout, ftp),
    }


def merge_actuals(events, actuals):
    """Overlay ridden workouts on the plan. An actual replaces the plan entry it names, or is added."""
    by_date = {e["date"]: e for e in events}
    for done in actuals.get("rides", []):
        target = by_date.get(done.get("planned_date", done["date"]))
        if target:
            target.update(done)
            target["status"] = "done"
        else:
            events.append({"id": f"a_{done['date']}", "type": "endurance", "status": "done", **done})
    events = [e for e in events if e["date"] not in actuals.get("skipped", []) or e.get("status") == "done"]
    for moved in actuals.get("moved", []):
        target = by_date.get(moved["from"])
        if target:
            target["date"] = moved["to"]
    return sorted(events, key=lambda e: e["date"])


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--athlete", required=True)
    ap.add_argument("--out-events")
    ap.add_argument("--out-page")
    ap.add_argument("--actuals")
    ap.add_argument("--today", help="YYYY-MM-DD; rides before this date are left out of the events file")
    args = ap.parse_args()

    with open(args.athlete) as f:
        athlete = json.load(f)
    rides, weeks = build(athlete)
    since = None
    if args.today:
        d = date.fromisoformat(args.today)
        since = (d - timedelta(days=d.weekday())).isoformat()
    ok = report(weeks, athlete["weekly_targets"], athlete["plan"].get("z2_z3_credit", {}), since)

    if args.out_events:
        keep = [r for r in rides if not args.today or r["date"] >= args.today]
        with open(args.out_events, "w") as f:
            json.dump([to_event(r) for r in keep], f, indent=1, ensure_ascii=False)
    if args.out_page:
        actuals = {}
        if args.actuals:
            with open(args.actuals) as f:
                actuals = json.load(f)
        page = {
            "updatedAt": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "ftp": athlete["ftp"],
            "events": merge_actuals([to_page_event(r, athlete["ftp"]) for r in rides], actuals),
            "form": actuals.get("form"),
            "tests": actuals.get("tests"),
            "hrZones": athlete.get("hr_zones"),
        }
        with open(args.out_page, "w") as f:
            json.dump(page, f, ensure_ascii=False, separators=(",", ":"))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
