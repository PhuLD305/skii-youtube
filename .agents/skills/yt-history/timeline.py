#!/usr/bin/env python3
"""timeline.py - dates for history scripts: Can Chi years, spans across BC/AD, and a sourced event
timeline checked against the script.

    python3 timeline.py canchi 1968 1789 938 "40" "208 TCN"
    python3 timeline.py between "40" 1789          # 1749 năm; also "111 TCN" 938, 1945-09-02 1975-04-30
    python3 timeline.py check events.csv                    # sorted timeline + problems
    python3 timeline.py check events.csv --script script.md # + years the script uses but no event backs

events.csv (header row required; extra columns are ignored):
    date,event,source,tier,calendar
    938,Trận Bạch Đằng,Đại Việt sử ký toàn thư (Ngoại kỷ q.5),A,
    ~1010,Dời đô về Thăng Long,Toàn thư (Bản kỷ q.2),A,
    1789-01-30,Đại phá quân Thanh (mùng 5 Tết Kỷ Dậu),Cương mục,A,duong
date: YYYY | YYYY-MM | YYYY-MM-DD | "~YYYY" (approximate) | "208 TCN" or "-208" (BC).
calendar: "am" if the day/month is from the lunar calendar as the chronicle records it, "duong"
if converted to the solar calendar. Never mix the two in one sentence.

There is no year 0: 1 TCN is followed by năm 1. Spans across it are computed that way.
"""
import argparse, csv, datetime as dt, os, re, sys

CAN = ["Giáp", "Ất", "Bính", "Đinh", "Mậu", "Kỷ", "Canh", "Tân", "Nhâm", "Quý"]
CHI = ["Tý", "Sửu", "Dần", "Mão", "Thìn", "Tỵ", "Ngọ", "Mùi", "Thân", "Dậu", "Tuất", "Hợi"]
NOW = dt.date.today().year


def parse_date(s):
    """-> (astronomical_year, month|None, day|None, approx, label). 1 TCN = 0, 2 TCN = -1."""
    raw = s.strip()
    approx = raw.startswith(("~", "khoảng", "c.", "ca."))
    t = re.sub(r"^(~|khoảng|c\.|ca\.)\s*", "", raw, flags=re.I)
    bc = bool(re.search(r"\b(TCN|BC|BCE|trước Công nguyên)\b", t, re.I)) or t.startswith("-")
    t = re.sub(r"\s*\b(TCN|BC|BCE|trước Công nguyên|SCN|AD|CE)\b", "", t, flags=re.I).lstrip("-").strip()
    m = re.fullmatch(r"(\d{1,4})(?:-(\d{1,2}))?(?:-(\d{1,2}))?", t)
    if not m:
        raise ValueError(f"cannot read date {s!r} (use YYYY, YYYY-MM-DD, ~YYYY, '208 TCN')")
    y = int(m.group(1))
    if y == 0:
        raise ValueError("there is no year 0: use 1 TCN or năm 1")
    mo = int(m.group(2)) if m.group(2) else None
    d = int(m.group(3)) if m.group(3) else None
    if mo and not 1 <= mo <= 12 or d and not 1 <= d <= 31:
        raise ValueError(f"bad month/day in {s!r}")
    astro = 1 - y if bc else y
    return astro, mo, d, approx, raw


def year_label(astro):
    return f"{1 - astro} TCN" if astro <= 0 else str(astro)


def canchi(astro):
    return f"{CAN[(astro - 4) % 10]} {CHI[(astro - 4) % 12]}"


def century(astro):
    if astro <= 0:
        return f"thế kỷ {to_roman((1 - astro - 1) // 100 + 1)} TCN"
    return f"thế kỷ {to_roman((astro - 1) // 100 + 1)}"


def to_roman(n):
    out = ""
    for v, r in ((1000, "M"), (900, "CM"), (500, "D"), (400, "CD"), (100, "C"), (90, "XC"),
                 (50, "L"), (40, "XL"), (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")):
        while n >= v:
            out += r; n -= v
    return out


def cmd_canchi(a):
    for s in a.years:
        y, mo, _, _, raw = parse_date(s)
        line = f"  {year_label(y):>9}  {canchi(y):<10} {century(y)}"
        if y <= NOW:
            line += f"   cách {NOW} là {NOW - y} năm"
        print(line)
    print("Năm Can Chi đổi vào Tết Nguyên đán (cuối tháng 1 - giữa tháng 2 dương lịch): một sự kiện "
          "tháng 1-2 dương lịch có thể thuộc năm Can Chi TRƯỚC. Tra lịch vạn niên cho ngày cụ thể.")


def cmd_between(a):
    d1, d2 = parse_date(a.start), parse_date(a.end)
    years = d2[0] - d1[0]
    out = f"  {d1[4]} -> {d2[4]}: {years} năm"
    if d1[1] and d2[1] and d1[0] > 0 and d2[0] > 0:
        try:
            x = dt.date(d1[0], d1[1], d1[2] or 1)
            z = dt.date(d2[0], d2[1], d2[2] or 1)
            full = z.year - x.year - ((z.month, z.day) < (x.month, x.day))
            days = f"{(z - x).days:,}".replace(",", ".")
            out += f" ({full} năm tròn, {days} ngày)"
        except ValueError:
            pass
    if d1[0] <= 0 < d2[0]:
        out += "  [qua mốc Công nguyên: không có năm 0]"
    print(out)
    if a.born:
        b = parse_date(a.born)
        print(f"  người sinh {b[4]}: khoảng {d1[0] - b[0]} tuổi lúc {d1[4]}, {d2[0] - b[0]} tuổi lúc {d2[4]} "
              "(tuổi ta thường cộng thêm 1; nói rõ dùng cách nào)")


def read_events(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    if not rows or "date" not in rows[0] or "event" not in rows[0]:
        sys.exit(f"{path}: need a header with at least: date,event,source")
    evs, errs = [], []
    for i, r in enumerate(rows, 2):
        try:
            y, mo, d, approx, raw = parse_date(r["date"])
        except ValueError as e:
            errs.append(f"line {i}: {e}")
            continue
        evs.append({"y": y, "m": mo, "d": d, "approx": approx, "raw": raw, "line": i,
                    "event": (r.get("event") or "").strip(), "source": (r.get("source") or "").strip(),
                    "tier": (r.get("tier") or "").strip().upper(), "cal": (r.get("calendar") or "").strip().lower()})
    return evs, errs


def script_years(path):
    """Years the script states: 'năm 938', '938 TCN', bare 1000-2099, 'thế kỷ X' is ignored."""
    found = []
    with open(path, encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            if line.lstrip().startswith("#"):
                continue
            for m in re.finditer(r"\b(?:năm|vào|từ|đến|tới|sang)\s+(\d{1,4})(\s*TCN)?\b|\b(1\d{3}|20\d{2})(\s*TCN)?\b",
                                 line, re.I):
                num = m.group(1) or m.group(3)
                bc = bool(m.group(2) or m.group(4))
                y = int(num)
                if y == 0 or (not bc and m.group(1) and y > NOW + 50):
                    continue
                found.append((n, 1 - y if bc else y, m.group(0).strip()))
    return found


def cmd_check(a):
    evs, errs = read_events(a.events)
    problems = list(errs)
    evs.sort(key=lambda e: (e["y"], e["m"] or 0, e["d"] or 0))
    print(f"{a.events}: {len(evs)} events, {year_label(evs[0]['y'])} -> {year_label(evs[-1]['y'])}" if evs else "no events")
    prev = None
    for e in evs:
        date = e["raw"] if (e["m"] or e["approx"]) else year_label(e["y"])
        gap = f"+{e['y'] - prev}n" if prev is not None and e["y"] != prev else ""
        flags = []
        if not e["source"]:
            flags.append("NO SOURCE")
        elif e["tier"] == "C":
            flags.append("tier C")
        if e["approx"]:
            flags.append("~")
        if e["m"] and e["cal"] not in ("am", "duong"):
            flags.append("âm/dương?")
        print(f"  {date:>12} {canchi(e['y']):<10} {gap:>6}  {e['event'][:58]:<58} {' '.join(flags)}")
        prev = e["y"]
        if not e["source"]:
            problems.append(f"line {e['line']}: '{e['event'][:40]}' has no source")
        if e["m"] and e["cal"] not in ("am", "duong"):
            problems.append(f"line {e['line']}: day/month given but calendar column is not 'am' or 'duong'")
        if e["m"] in (1, 2) and e["cal"] == "duong":
            problems.append(f"line {e['line']}: Jan/Feb solar date - check the Can Chi year (before Tết = previous year)")
    seen = {}
    for e in evs:
        k = re.sub(r"\W+", " ", e["event"].lower()).strip()
        if k in seen and seen[k] != e["y"]:
            problems.append(f"'{e['event'][:40]}' appears with two dates: {year_label(seen[k])} and {year_label(e['y'])}")
        seen[k] = e["y"]

    if a.script:
        years = script_years(a.script)
        known = {e["y"] for e in evs}
        loose = [(n, y, t) for n, y, t in years if y not in known]
        for n, y, t in loose:
            problems.append(f"{a.script} line {n}: '{t}' is not in the timeline (add it with a source, or cut it)")
        back = [(n, y, t, py) for (n, y, t), (_, py, _) in zip(years[1:], years) if y < py]
        if back:
            print(f"  script jumps back in time {len(back)}x (fine for a flashback, confusing if not signposted):")
            for n, y, t, py in back[:8]:
                print(f"    line {n}: {year_label(py)} -> {year_label(y)}")
    if problems:
        print(f"{len(problems)} problem(s):")
        for p in problems[:30]:
            print("  - " + p)
        sys.exit(1)
    print("Timeline OK.")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("canchi", help="Can Chi, century and years-ago for years")
    s.add_argument("years", nargs="+")
    s.set_defaults(fn=cmd_canchi)
    s = sub.add_parser("between", help="span between two dates (handles BC/AD)")
    s.add_argument("start"); s.add_argument("end")
    s.add_argument("--born", help="birth year of a person, to get their age at both dates")
    s.set_defaults(fn=cmd_between)
    s = sub.add_parser("check", help="sorted, sourced timeline; optional script cross-check")
    s.add_argument("events")
    s.add_argument("--script")
    s.set_defaults(fn=cmd_check)
    a = p.parse_args()
    try:
        a.fn(a)
    except ValueError as e:
        sys.exit(str(e))


if __name__ == "__main__":
    main()
