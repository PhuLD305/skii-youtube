#!/usr/bin/env python3
"""claims.py - a claims ledger for a fact-based script: every number, date, superlative and quote
gets a source before the script is recorded.

    python3 claims.py extract script.md                  # -> script.claims.json (ledger to fill in)
    python3 claims.py check script.md                    # what is still unsourced / changed / new
    python3 claims.py sources script.md                  # the "Nguồn" block for the description

The ledger is JSON, one entry per claim:
    {"id": "c07", "line": 12, "text": "...", "kinds": ["number", "year"],
     "source": "World Bank WDI, NY.GDP.PCAP.CD, truy cập 2025-11-30", "url": "https://...",
     "tier": "A", "status": "ok", "note": ""}
tier:   A primary/official (statistics office, peer-reviewed paper, archive document, law text)
        B solid secondary (academic book, encyclopedia, major outlet citing a named primary)
        C pointer only (Wikipedia, blog, forum, AI answer) - never enough on its own
status: ok | soften (rewrite with less certainty) | cut (remove from the script) | todo

Run `extract` again after editing the script: entries whose sentence is unchanged (or nearly) keep
their source; new sentences come in as todo; sentences that vanished are listed and dropped.
`check` exits 1 while any claim is todo, tier C only, or missing a source - use it as the gate
before recording.
"""
import argparse, difflib, json, os, re, sys

PATTERNS = {
    "number": r"\d|\b(một|hai|ba|bốn|năm|sáu|bảy|tám|chín|mười|trăm|nghìn|ngàn|triệu|tỷ|tỉ)\s+(người|lần|năm|tấn|km|nghìn|triệu|tỷ|phần trăm)|\bgấp\s+(đôi|ba|\w+\s+lần)|\b(million|billion|thousand|percent|twice|half)\b",
    "year": r"\b(1\d{3}|20\d{2})\b|\bthế kỷ\b|\bthập niên\b|\bTCN\b|\bSCN\b|\b(BC|AD|BCE|CE)\b|\bcentury\b",
    "superlative": r"\b(lớn|nhỏ|cao|thấp|dài|nhanh|chậm|nhiều|ít|giàu|nghèo|sớm|muộn|đông|mạnh|yếu)\s+nhất\b|\bđầu tiên\b|\bduy nhất\b|\bkỷ lục\b|\bchưa từng\b|\bchưa bao giờ\b|\bkhông ai\b|\bmọi\s+\w+\s+đều\b|\b(first|only|largest|biggest|smallest|fastest|most|least|never|ever|record)\b",
    "ranking": r"\b(lớn|nhỏ|cao|thấp|dài|giàu|nghèo|đông|mạnh)\s+thứ\s+(hai|ba|tư|năm|\d+)\b|\bđứng\s+(đầu|thứ)\b|\bhàng đầu\b|\btop\s*\d+|\bxếp hạng\b|\b(second|third)[- ]largest\b|\branked\b",
    "quote": r"[“\"«].{8,}?[”\"»]|\b(từng nói|nói rằng|viết rằng|tuyên bố|khẳng định rằng|said|wrote)\b",
    "attribution": r"\btheo\s+(một\s+)?(nghiên cứu|báo cáo|số liệu|thống kê|các nhà|giáo sư|tiến sĩ|sử|sách|tài liệu|[A-ZĐ])|\b(according to|study|studies|research shows)\b",
    "certainty": r"\b(chứng minh|đã được chứng minh|khoa học đã|chắc chắn|100%|gây ra|là nguyên nhân|dẫn đến việc|proven|proves|causes)\b",
}
RX = {k: re.compile(v, re.IGNORECASE) for k, v in PATTERNS.items()}


def sentences(path):
    """(line_no, sentence) for every sentence in the script. Markdown headings and code fences are
    skipped; [ON SCREEN: ...] text is kept, because a number on screen is a claim too."""
    out, fence = [], False
    with open(path, encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            s = line.strip()
            if s.startswith("```"):
                fence = not fence
                continue
            if fence or not s or s.startswith("#") or set(s) <= set("-*_|: "):
                continue
            s = re.sub(r"^[-*>\d.)\s]+", "", s) if re.match(r"^([-*>]|\d+[.)])\s", s) else s
            for part in re.split(r"(?<=[.!?…])\s+(?=[A-ZĐÀ-Ỹ“\"\[(])", s):
                part = part.strip()
                if len(part) >= 12:
                    out.append((n, part))
    return out


def kinds(text):
    # a bare list number or a time code is not a claim
    probe = re.sub(r"\b\d{1,2}:\d{2}(:\d{2})?\b", "", text)
    return [k for k, rx in RX.items() if rx.search(probe)]


def norm(t):
    return re.sub(r"\W+", " ", t.lower()).strip()


def ledger_path(script, given):
    return given or os.path.splitext(script)[0] + ".claims.json"


def load(path):
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def save(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
        f.write("\n")


def match(old, text):
    """Best old entry for a sentence: exact, else >= 0.85 similar (a typo fix keeps its source)."""
    t = norm(text)
    best, score = None, 0.0
    for e in old:
        if norm(e["text"]) == t:
            return e, 1.0
        r = difflib.SequenceMatcher(None, norm(e["text"]), t).ratio()
        if r > score:
            best, score = e, r
    return (best, score) if score >= 0.85 else (None, score)


def cmd_extract(a):
    path = ledger_path(a.script, a.ledger)
    old = load(path)
    used, new, kept, changed = set(), [], 0, 0
    next_id = 1 + max([int(e["id"][1:]) for e in old if re.fullmatch(r"c\d+", e.get("id", ""))] or [0])
    for line, text in sentences(a.script):
        k = kinds(text)
        if not k:
            continue
        e, score = match([o for o in old if o["id"] not in used], text)
        if e:
            used.add(e["id"])
            if score < 1.0:
                changed += 1
                e = dict(e, note=(e.get("note", "") + " | sentence edited, re-check the source").strip(" |"))
            else:
                kept += 1
            new.append(dict(e, line=line, text=text, kinds=k))
        else:
            new.append({"id": f"c{next_id:02d}", "line": line, "text": text, "kinds": k,
                        "source": "", "url": "", "tier": "", "status": "todo", "note": ""})
            next_id += 1
    gone = [e for e in old if e["id"] not in used]
    save(path, new)
    fresh = len(new) - kept - changed
    print(f"Wrote {path}: {len(new)} claims ({kept} unchanged, {changed} edited, {fresh} new"
          + (f", {len(gone)} no longer in the script" if gone else "") + ")")
    for e in gone[:10]:
        print(f"  dropped {e['id']}: {e['text'][:80]}")
    by = {}
    for e in new:
        for k in e["kinds"]:
            by[k] = by.get(k, 0) + 1
    print("  by kind: " + ", ".join(f"{k} {v}" for k, v in sorted(by.items(), key=lambda x: -x[1])))


def problems(e):
    p = []
    st = e.get("status") or "todo"
    if st == "cut":
        return ["marked cut but still in the script"]
    if st == "todo":
        p.append("todo")
    if st in ("ok", "soften", "todo") and not e.get("source"):
        p.append("no source")
    if e.get("source") and e.get("tier", "").upper() not in ("A", "B", "C"):
        p.append("tier not set")
    if e.get("tier", "").upper() == "C":
        p.append("tier C only: find the primary it cites")
    if "certainty" in e.get("kinds", []) and st == "ok" and e.get("tier", "").upper() != "A":
        p.append("certainty/causal wording ('chứng minh', 'gây ra') needs a tier A source, or soften it")
    if "quote" in e.get("kinds", []) and e.get("tier", "").upper() != "A" and e.get("source"):
        p.append("quote without a primary source (misattributed quotes are common)")
    return p


def cmd_check(a):
    path = ledger_path(a.script, a.ledger)
    if not os.path.exists(path):
        sys.exit(f"No ledger at {path}. Run: python3 claims.py extract {a.script}")
    led = load(path)
    current = {norm(t) for _, t in sentences(a.script)}
    stale = [e for e in led if norm(e["text"]) not in current]
    untracked = [(n, t) for n, t in sentences(a.script) if kinds(t)
                 and not any(norm(e["text"]) == norm(t) for e in led)]
    bad = [(e, problems(e)) for e in led if e not in stale and problems(e)]
    tiers = {}
    for e in led:
        if e not in stale and e.get("source"):
            tiers[e.get("tier", "?").upper() or "?"] = tiers.get(e.get("tier", "?").upper() or "?", 0) + 1
    ok = len(led) - len(stale) - len(bad)
    print(f"{a.script}: {len(led) - len(stale)} claims, {ok} ready, {len(bad)} need work"
          + (f", tiers {dict(sorted(tiers.items()))}" if tiers else ""))
    for e, p in bad[: a.limit]:
        print(f"  {e['id']} line {e['line']}: {'; '.join(p)}\n      {e['text'][:110]}")
    if len(bad) > a.limit:
        print(f"  ... and {len(bad) - a.limit} more")
    if untracked:
        print(f"  {len(untracked)} claim-like sentence(s) not in the ledger. Re-run extract.")
    if stale:
        print(f"  {len(stale)} ledger entries no longer match the script. Re-run extract.")
    if bad or untracked or stale:
        sys.exit(1)
    print("All claims sourced. Ready to record.")


def cmd_sources(a):
    led = load(ledger_path(a.script, a.ledger))
    seen, lines = set(), []
    for e in led:
        if e.get("status") == "cut" or not e.get("source"):
            continue
        key = (e["source"].strip(), e.get("url", "").strip())
        if key in seen:
            continue
        seen.add(key)
        lines.append(f"- {e['source'].strip()}" + (f" {e['url'].strip()}" if e.get("url") else ""))
    if not lines:
        sys.exit("No sourced claims yet.")
    print("Nguồn / Sources:")
    print("\n".join(lines))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    for name, fn, h in (("extract", cmd_extract, "find claims, merge with the existing ledger"),
                        ("check", cmd_check, "gate: exit 1 while anything is unsourced"),
                        ("sources", cmd_sources, "print the sources block for the description")):
        s = sub.add_parser(name, help=h)
        s.add_argument("script")
        s.add_argument("--ledger", help="ledger path (default: <script>.claims.json)")
        s.add_argument("--limit", type=int, default=25, help="max problems to list")
        s.set_defaults(fn=fn)
    a = p.parse_args()
    if not os.path.isfile(a.script):
        sys.exit(f"no such file: {a.script}")
    a.fn(a)


if __name__ == "__main__":
    main()
