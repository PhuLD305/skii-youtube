#!/usr/bin/env python3
"""facts_check.py - time-sensitive facts the skills depend on (YouTube limits, API behaviour,
Vietnamese rules): which are due for a re-check, which were never verified against a source,
and whether the text that states them is still where facts.json says.

    python3 tests/facts_check.py                 # due / unverified / missing, exit 1 if any is missing
    python3 tests/facts_check.py --all           # every fact with its age
    python3 tests/facts_check.py --verified ypp-2027 [--date 2027-01-15]   # after re-checking the source

The list lives in .agents/skills/_lib/facts.json. When a fact changes: update the skill text and
code, then the fact entry (text, source, verified date).
"""
import argparse, datetime as dt, json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILLS = os.path.join(ROOT, ".agents", "skills")
FACTS = os.path.join(SKILLS, "_lib", "facts.json")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--all", action="store_true")
    p.add_argument("--verified", metavar="ID")
    p.add_argument("--date", default=dt.date.today().isoformat())
    a = p.parse_args()
    facts = json.load(open(FACTS, encoding="utf-8"))
    if a.verified:
        hit = [f for f in facts if f["id"] == a.verified]
        if not hit:
            sys.exit(f"no fact {a.verified}")
        hit[0]["verified"] = a.date
        with open(FACTS, "w", encoding="utf-8") as fh:
            json.dump(facts, fh, ensure_ascii=False, indent=1)
            fh.write("\n")
        print(f"{a.verified}: verified {a.date}")
        return
    today = dt.date.today()
    due, never, missing = [], [], []
    for f in facts:
        for path, needle in f["where"]:
            full = os.path.join(SKILLS, path)
            if not os.path.exists(full) or needle not in open(full, encoding="utf-8").read():
                missing.append((f["id"], path, needle))
        if not f.get("verified"):
            never.append(f)
            continue
        age = (today - dt.date.fromisoformat(f["verified"])).days
        f["_age"] = age
        if age > f.get("review_days", 365):
            due.append(f)
        if a.all:
            print(f"  {age:>4}d  {f['id']:<26} {f['fact'][:80]}")
    print(f"{len(facts)} facts: {len(due)} due for re-check, {len(never)} never verified against a source, "
          f"{len(missing)} text location(s) missing")
    for f in due:
        print(f"  DUE    {f['id']}: verified {f['verified']} ({f['_age']}d > {f['review_days']}d)  {f['source']}")
    for f in never:
        print(f"  VERIFY {f['id']}: {f['fact'][:90]}  [{f['source']}]")
    for fid, path, needle in missing:
        print(f"  MISSING {fid}: '{needle}' no longer in {path} (text changed? update facts.json)")
    sys.exit(1 if missing else 0)


if __name__ == "__main__":
    main()
