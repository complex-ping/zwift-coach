#!/usr/bin/env python3
"""Repair Zwift FIT files that Intervals.icu or other tools can't read.

  fit_tools.py inspect in.fit              # record count, gaps, size check
  fit_tools.py fix in.fit out.fit          # set the header data size and both CRCs
  fit_tools.py fill in.fit out.fit [--lifts 1321,4283]   # also fill timestamp gaps with estimated records

Zwift has written files with a header data size of 0 and with about 10 minutes of records missing
in blocks. `fix` only repairs the header. `fill` invents the missing seconds from the neighbouring
records (power, HR, cadence, position, altitude, speed interpolated), so the result is a
reconstruction: say so in the activity description. Needs only the standard library; inspect also
uses fitparse if installed (pip install fitparse in a virtualenv).
"""
import argparse
import math
import struct
import sys

_CRC = [0x0000, 0xCC01, 0xD801, 0x1400, 0xF001, 0x3C00, 0x2800, 0xE401,
        0xA001, 0x6C00, 0x7800, 0xB401, 0x5000, 0x9C01, 0x8801, 0x4400]


def crc(data, c=0):
    for x in data:
        t = _CRC[c & 0xF]; c = (c >> 4) & 0xFFF; c = c ^ t ^ _CRC[x & 0xF]
        t = _CRC[c & 0xF]; c = (c >> 4) & 0xFFF; c = c ^ t ^ _CRC[(x >> 4) & 0xF]
    return c


def walk(d, end=None):
    """Split a FIT file into messages: (start, body_start, definition, 'def'|'data')."""
    pos, end, defs, msgs = d[0], end if end is not None else len(d) - 2, {}, []
    while pos < end:
        h = d[pos]; start = pos; pos += 1
        if h & 0x80:
            dm = defs[(h >> 5) & 3]; msgs.append((start, pos, dm, "data")); pos += dm["size"]; continue
        lt = h & 0xF
        if h & 0x40:
            has_dev = h & 0x20
            pos += 1
            arch = d[pos]; pos += 1
            gm = struct.unpack(">H" if arch else "<H", d[pos:pos + 2])[0]; pos += 2
            n = d[pos]; pos += 1
            fl = []
            for _ in range(n):
                fl.append((d[pos], d[pos + 1], d[pos + 2])); pos += 3
            dev = 0
            if has_dev:
                nd = d[pos]; pos += 1
                for _ in range(nd):
                    dev += d[pos + 1]; pos += 3
            defs[lt] = {"gm": gm, "fl": fl, "size": sum(f[1] for f in fl) + dev, "arch": arch}
            msgs.append((start, pos, defs[lt], "def"))
        else:
            dm = defs[lt]; msgs.append((start, pos, dm, "data")); pos += dm["size"]
    return msgs, pos


def finish(body):
    """Write the header data size and both CRCs for a file whose body (header + records) is complete."""
    out = bytearray(body)
    hl = out[0]
    out[4:8] = struct.pack("<I", len(out) - hl)
    if hl == 14:
        out[12:14] = struct.pack("<H", crc(out[:12]))
    return bytes(out) + struct.pack("<H", crc(out))


def fix(d):
    return finish(d[:-2])


def _offsets(dm):
    o, p = {}, 0
    for n, s, b in dm["fl"]:
        o[n] = (p, s); p += s
    return o


def fill(d, lift_starts=()):
    msgs, _ = walk(d)
    recs = [m for m in msgs if m[2]["gm"] == 20 and m[3] == "data"]
    dm = recs[0][2]; O = _offsets(dm)
    get = lambda r, n, sg=False: int.from_bytes(r[O[n][0]:O[n][0] + O[n][1]], "little", signed=sg)

    def put(r, n, v, sg=False):
        r[O[n][0]:O[n][0] + O[n][1]] = int(round(v)).to_bytes(O[n][1], "little", signed=sg)

    t0 = get(bytearray(d[recs[0][1]:recs[0][1] + dm["size"]]), 253)
    out, last, added = bytearray(d[:recs[0][0]]), None, 0
    sc = 180 / 2 ** 31
    for m in msgs:
        if m[3] == "def" or m[2]["gm"] != 20:
            out += d[m[0]:m[1]] if m[3] == "def" else d[m[0]:m[0] + 1 + m[2]["size"]]
            continue
        rec = bytearray(d[m[1]:m[1] + dm["size"]])
        t = get(rec, 253)
        if last is not None and t - get(last, 253) > 5:
            ta, n = get(last, 253), t - get(last, 253)
            la, lo = get(last, 0, True) * sc, get(last, 1, True) * sc
            lb, lob = get(rec, 0, True) * sc, get(rec, 1, True) * sc
            p1, p2 = math.radians(la), math.radians(lb)
            hv = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lob - lo) / 2) ** 2
            speed = 2 * 6371000 * math.asin(math.sqrt(hv)) / n * 1000
            for k in range(1, n):
                f, tt = k / n, ta + k
                nr = bytearray(last)
                put(nr, 253, tt)
                for fld, sg in ((0, True), (1, True)):
                    put(nr, fld, get(last, fld, sg) + (get(rec, fld, sg) - get(last, fld, sg)) * f, sg)
                put(nr, 73, speed)
                for fld in (78, 2, 3):
                    put(nr, fld, get(last, fld) + (get(rec, fld) - get(last, fld)) * f)
                base = get(last, 7) + (get(rec, 7) - get(last, 7)) * f
                lift = any(s <= tt - t0 < s + 180 for s in lift_starts)
                put(nr, 7, base + (9 if lift else 0))
                put(nr, 4, (get(last, 4) + get(rec, 4)) / 2)
                out += d[m[0]:m[0] + 1] + nr; added += 1
        out += d[m[0]:m[0] + 1] + rec; last = rec
    print(f"added {added} estimated records", file=sys.stderr)
    return finish(bytes(out))


def inspect(d):
    msgs, pos = walk(d)
    recs = [m for m in msgs if m[2]["gm"] == 20 and m[3] == "data"]
    print(f"size {len(d)} bytes, header data size {struct.unpack('<I', d[4:8])[0]}, {len(recs)} records")
    if not recs:
        return
    dm = recs[0][2]; O = _offsets(dm)
    ts = [int.from_bytes(d[m[1] + O[253][0]:m[1] + O[253][0] + 4], "little") for m in recs]
    gaps = [(a, b - a) for a, b in zip(ts, ts[1:]) if b - a > 5]
    print(f"recorded {len(ts)} s over {ts[-1] - ts[0]} s; {len(gaps)} gaps:", [g[1] for g in gaps])


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["inspect", "fix", "fill"])
    ap.add_argument("src"); ap.add_argument("dst", nargs="?")
    ap.add_argument("--lifts", default="", help="seconds from start where 3-minute tempo lifts begin")
    a = ap.parse_args()
    data = open(a.src, "rb").read()
    if a.cmd == "inspect":
        inspect(data)
    else:
        if not a.dst:
            sys.exit("dst required")
        lifts = [int(x) for x in a.lifts.split(",") if x]
        out = fix(data) if a.cmd == "fix" else fill(fix(data), lifts)
        open(a.dst, "wb").write(out)
