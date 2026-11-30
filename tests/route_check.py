#!/usr/bin/env python3
"""route_check.py - does each test request point at the right skill, judged only by the skill
descriptions? A lexical proxy for how an agent picks a skill: it catches descriptions that are too
alike or that miss the words people actually use. It is not the agent itself; passing here is
necessary, not sufficient.

    python3 tests/route_check.py                 # accuracy on tests/routing.jsonl, misses with top-3
    python3 tests/route_check.py --overlap       # skill pairs whose descriptions are most alike
    python3 tests/route_check.py --q "câu hỏi"   # rank skills for one request

Scoring: BM25 over description tokens (accent-insensitive syllables and syllable pairs). Phrases in
"quotes" inside a description count double (they are the trigger phrases). Words after a
"... : yt-x" redirect ("Không dùng cho ...") are ignored for that skill.
"""
import argparse, glob, json, math, os, re, sys, unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILLS = os.path.join(ROOT, ".agents", "skills")
STOP = set("""và của là có không những các một cho với trong được này đã khi thì mà để từ về ra vào lại cũng
như nên rồi sẽ đang bị tại hay hoặc nhưng nếu vì do theo trên dưới sau trước đến tới ở đó đây bạn mình tôi ta
họ nó giúp xem dùng video youtube kênh the a an of to in on for and or is are use with""".split())


def fold(s):
    s = unicodedata.normalize("NFD", s.lower()).replace("đ", "d")
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


def toks(text):
    # drop stopwords BEFORE removing accents: "tải" (download) and "tại" (at) both fold to "tai"
    raw = re.findall(r"\w+", unicodedata.normalize("NFC", text.lower()))
    w = [fold(x) for x in raw if x not in STOP]
    w = [x for x in w if re.fullmatch(r"[a-z0-9]+", x)]
    return w + [a + "_" + b for a, b in zip(w, w[1:])]


def load_skills():
    out = {}
    for p in sorted(glob.glob(os.path.join(SKILLS, "*", "SKILL.md"))):
        s = open(p, encoding="utf-8").read()
        fm = s.split("\n---", 1)[0]
        m = re.search(r"^description:\s*>-?\s*\n((?:\s{2,}.*\n?)+)|^description:\s*\"(.*?)\"\s*$", fm, re.M)
        desc = " ".join((m.group(1) or m.group(2) or "").split()) if m else ""
        name = os.path.basename(os.path.dirname(p))
        # drop redirect clauses ("Cắt theo timecode: yt-video.") so they do not attract those requests
        own = re.sub(r"[^.]*:\s*yt-[\w-]+[^.]*\.", " ", desc)
        quoted = " ".join(re.findall(r"\"([^\"]+)\"", own))
        out[name] = toks(own) + toks(quoted)
    return out


class BM25:
    def __init__(self, docs, k1=1.4, b=0.6):
        self.docs, self.k1, self.b = docs, k1, b
        self.avg = sum(len(d) for d in docs.values()) / len(docs)
        df = {}
        for d in docs.values():
            for t in set(d):
                df[t] = df.get(t, 0) + 1
        n = len(docs)
        self.idf = {t: math.log(1 + (n - f + 0.5) / (f + 0.5)) for t, f in df.items()}

    def score(self, q):
        qt = toks(q)
        res = {}
        for name, d in self.docs.items():
            s = 0.0
            for t in set(qt):
                tf = d.count(t)
                if tf:
                    s += self.idf[t] * tf * (self.k1 + 1) / (tf + self.k1 * (1 - self.b + self.b * len(d) / self.avg))
            res[name] = s
        return sorted(res.items(), key=lambda x: -x[1])


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--q"); p.add_argument("--overlap", action="store_true")
    p.add_argument("--tests", default=os.path.join(ROOT, "tests", "routing.jsonl"))
    p.add_argument("--min", type=float, default=0.8, help="accuracy below this exits 1")
    a = p.parse_args()
    skills = load_skills()
    bm = BM25(skills)
    if a.q:
        for n, s in bm.score(a.q)[:5]:
            print(f"  {s:6.2f}  {n}")
        return
    if a.overlap:
        names = sorted(skills)
        sets = {n: set(t for t in skills[n] if "_" not in t) for n in names}
        pairs = sorted(((len(sets[x] & sets[y]) / max(1, len(sets[x] | sets[y])), x, y)
                        for i, x in enumerate(names) for y in names[i + 1:]), reverse=True)
        for j, x, y in pairs[:12]:
            print(f"  {j:.2f}  {x} ~ {y}")
        return
    tests = [json.loads(l) for l in open(a.tests, encoding="utf-8") if l.strip()]
    ok, miss = 0, []
    for t in tests:
        r = bm.score(t["q"])
        if r[0][0] == t["expect"] or r[0][0] in t.get("also", []):   # "also": requests that need both skills
            ok += 1
        else:
            miss.append((t, r[:3]))
    acc = ok / len(tests)
    print(f"{ok}/{len(tests)} requests routed to the expected skill ({acc:.0%}) by description alone")
    for t, r in miss:
        print(f"  MISS “{t['q']}” expected {t['expect']}; got " + ", ".join(f"{n} {s:.1f}" for n, s in r))
    sys.exit(0 if acc >= a.min else 1)


if __name__ == "__main__":
    main()
