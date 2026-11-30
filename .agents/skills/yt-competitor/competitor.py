#!/usr/bin/env python3
"""competitor.py - what other channels publish, what works for them, and how their scripts are built.
Public pages only, through yt-dlp (no API key, never a logged-in session).

    # 1. collect: long videos + Shorts of each channel (and yours, marked --mine)
    python3 competitor.py collect @kenhA @kenhB https://www.youtube.com/@kenhC --mine @kenhcuaban -o comp.json
    # 2. numbers: per channel - medians, cadence, length, title patterns, topics that over/under-perform
    python3 competitor.py report comp.json [--channel "Kênh A"]
    # 3. side by side + topics that work for them that you have not made
    python3 competitor.py compare comp.json
    # 4. transcripts of each channel's top videos (and weakest, for contrast)
    python3 competitor.py transcripts comp.json --top 5 --contrast 3 --out comp_tx
    # 5. how the scripts are built: openings, pace, structure, CTA, voice
    python3 competitor.py scripts comp_tx

Views are compared as a MULTIPLE of the channel's own median (a 400k video on a channel whose
median is 30k matters; on a 2M-subscriber channel it is a normal day). Videos younger than
--min-age days (default 14) are left out of medians and multiples: they have not finished
collecting views. Upload dates from the channel page are approximate ("3 weeks ago").
"""
import argparse, collections, datetime as dt, glob, json, math, os, re, shutil, statistics, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SKILLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(SKILLS, "yt-script"))
try:
    import ytlang
    import hookscore
except Exception:                      # still usable without yt-script
    ytlang = hookscore = None
FETCH = os.path.join(SKILLS, "yt-fetch", "fetch.py")
FORMULAS = []
try:
    with open(os.path.join(SKILLS, "yt-script", "hooks.json"), encoding="utf-8") as f:
        FORMULAS = json.load(f)["hooks"]
except Exception:
    pass

STOP = set("""và của là có không những các một cho với trong được này đã khi thì mà để từ về ra vào lại
cũng như nên rồi sẽ đang bị tại hay hoặc nhưng nếu vì do theo trên dưới sau trước đến tới ở đó đây
bạn mình tôi ta họ nó chúng anh em chị ai gì sao nào bao thế vậy rất quá lắm nhất hơn đều mới cả
phần tập full official video clip mv hd ep part review vlog shorts short
the a an of to in on for and or is are be with how why what who when your you my i it this that
from at by as vs vs. do does did can will not no new all top""".split())


def nfc(s):
    return ytlang.nfc(s) if ytlang else s


# ---------------------------------------------------------------- collect

def ytdlp():
    if shutil.which("yt-dlp"):
        return ["yt-dlp"]
    if shutil.which("uvx"):
        return ["uvx", "--from", "yt-dlp[default]", "yt-dlp"]
    try:
        import yt_dlp  # noqa: F401
        return [sys.executable, "-m", "yt_dlp"]
    except ImportError:
        sys.exit("yt-dlp not found: brew install yt-dlp  (or brew install uv)")


def channel_url(s):
    s = s.strip().rstrip("/")
    if s.startswith("@"):
        return "https://www.youtube.com/" + s
    if re.match(r"^UC[\w-]{20,}$", s):
        return "https://www.youtube.com/channel/" + s
    return re.sub(r"/(videos|shorts|streams|featured)$", "", s)


def flat(url, limit):
    cmd = ytdlp() + ["--flat-playlist", "-J", "--playlist-end", str(limit),
                     "--extractor-args", "youtubetab:approximate_date", url]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        err = [l for l in r.stderr.splitlines() if "ERROR" in l]
        if "does not have a" in r.stderr or "This channel does not have" in r.stderr:
            return None
        raise RuntimeError((err[-1] if err else r.stderr.strip()[-300:])[:300])
    return json.loads(r.stdout)


def cmd_collect(a):
    targets = [(c, False) for c in a.channels] + [(c, True) for c in (a.mine or [])]
    if not targets:
        sys.exit("give at least one channel")
    out = {"collected_at": dt.date.today().isoformat(), "channels": []}
    if os.path.exists(a.output) and not a.force:
        sys.exit(f"{a.output} exists. Use another -o or --force.")
    for raw, mine in targets:
        base = channel_url(raw)
        try:
            long_ = flat(base + "/videos", a.limit)
            shorts = flat(base + "/shorts", a.shorts_limit) if a.shorts_limit else None
        except RuntimeError as e:
            print(f"  {raw}: failed - {e}", file=sys.stderr)
            continue
        if not long_ and not shorts:
            print(f"  {raw}: nothing found", file=sys.stderr)
            continue
        meta = long_ or shorts
        ch = {"name": meta.get("channel") or meta.get("uploader") or raw, "handle": meta.get("uploader_id"),
              "id": meta.get("channel_id"), "url": base, "subscribers": meta.get("channel_follower_count"),
              "mine": mine, "videos": []}
        for kind, data in (("long", long_), ("short", shorts)):
            for e in (data or {}).get("entries") or []:
                if not e or not e.get("id"):
                    continue
                ts = e.get("timestamp")
                ch["videos"].append({
                    "id": e["id"], "title": nfc(e.get("title") or ""), "views": e.get("view_count"),
                    "duration": e.get("duration"), "kind": kind,
                    "date": dt.datetime.fromtimestamp(ts, dt.timezone.utc).date().isoformat() if ts else None,
                    "url": f"https://www.youtube.com/{'shorts/' if kind == 'short' else 'watch?v='}{e['id']}"})
        nl = sum(v["kind"] == "long" for v in ch["videos"])
        print(f"  {ch['name']}{' (của bạn)' if mine else ''}: {nl} video dài, {len(ch['videos']) - nl} Shorts, "
              f"{fmt(ch['subscribers'])} sub")
        out["channels"].append(ch)
    with open(a.output, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print(f"Wrote {a.output}")


# ---------------------------------------------------------------- numbers

def fmt(n):
    if n is None:
        return "?"
    n = float(n)
    for lim, w in ((1e9, " tỷ"), (1e6, "M"), (1e3, "K")):
        if abs(n) >= lim:
            return f"{n / lim:.1f}".rstrip("0").rstrip(".").replace(".", ",") + w
    return str(int(n))


def load(path):
    with open(path, encoding="utf-8") as f:
        d = json.load(f)
    return d, dt.date.fromisoformat(d["collected_at"])


def age(v, today):
    return (today - dt.date.fromisoformat(v["date"])).days if v.get("date") else None


def scored(ch, today, min_age, kind="long"):
    """Videos of one kind that are old enough, each with views / median of its kind."""
    vs = [v for v in ch["videos"] if v["kind"] == kind and v.get("views") is not None]
    mature = [v for v in vs if (age(v, today) is None or age(v, today) >= min_age)]
    if len(mature) < 4:
        return [], None
    med = statistics.median(v["views"] for v in mature) or 1
    return [dict(v, mult=v["views"] / med) for v in mature], med


VI_MARKS = re.compile(r"[àáảãạăằắẳẵặâầấẩẫậèéẻẽẹêềếểễệìíỉĩịòóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵđ]")


def series_of(title):
    """Series / format markers: hashtags and the part after the last '|' (e.g. '#HaveASip 246',
    'Kháng Thương SS3 EP7'), with episode numbers removed."""
    t = nfc(title)
    out = {h.lower() for h in re.findall(r"#(\w{3,})", t)}
    if "|" in t:
        tail = re.sub(r"#\w+", " ", t.rsplit("|", 1)[1])
        tail = re.sub(r"\b(ss|ep|season|tập|phần|part|s)\s*\d+\b|\d+", " ", tail, flags=re.I)
        tail = " ".join(tail.split()).strip(" -–—:").lower()
        if 2 < len(tail) <= 40:
            out.add(tail)
    return out


def tokens(title):
    """Topic phrases from the main part of a title (series tail and hashtags removed). Vietnamese
    words are mostly two syllables, so bigrams; single words only for English titles."""
    t = nfc(title)
    main = t.rsplit("|", 1)[0] if "|" in t else t
    main = re.sub(r"#\w+|@\w+", " ", main).lower()
    main = re.sub(r"[\[\]()\"“”‘’'!?.:,;…\-–—/]+", " ", main)
    w = [x for x in main.split() if x and not re.search(r"\d", x)]
    english = not VI_MARKS.search(main)
    out = set()
    for i, x in enumerate(w):
        if english and x not in STOP and len(x) > 3:
            out.add(x)
        if i + 1 < len(w) and x not in STOP and w[i + 1] not in STOP:
            out.add(x + " " + w[i + 1])
    return out


def chain(phrases):
    """Join overlapping word pairs that always appear together: "thầy minh" + "minh niệm" +
    "niệm thùy" + "thùy minh" -> "thầy minh niệm thùy minh"."""
    words = [p.split() for p in phrases]
    pairs = [w for w in words if len(w) == 2]
    if len(pairs) < 2:
        return max(phrases, key=len)
    nxt = {}
    for a, b in pairs:
        nxt.setdefault(a, b)
    starts = [a for a, b in pairs if a not in {y for _, y in pairs}] or [pairs[0][0]]
    best = ""
    for st in starts:
        seq, seen, cur = [st], {st}, st
        while cur in nxt and nxt[cur] not in seen and len(seq) < 8:
            cur = nxt[cur]; seq.append(cur); seen.add(cur)
        if len(seq) > len(best.split()):
            best = " ".join(seq)
    return best or max(phrases, key=len)


def topic_index(videos):
    df = collections.defaultdict(dict)
    for v in videos:
        for t in tokens(v["title"]):
            df[t][v["id"]] = v["mult"]
    return df


def topics(videos, min_n=3):
    """Topic phrases with n videos and their median multiple. Phrases that cover exactly the same
    videos are one topic, so they are merged into the longest phrase."""
    df = topic_index(videos)
    groups = collections.defaultdict(list)
    for t, ids in df.items():
        if len(ids) >= min_n:
            groups[frozenset(ids)].append(t)
    rows = [(chain(ts), len(ids), statistics.median(df[ts[0]].values())) for ids, ts in groups.items()]
    return sorted(rows, key=lambda r: (-r[1], r[0]))


def formula(title):
    best, hits = "—", 0
    for f in FORMULAS:
        n = sum(1 for p in f["match"] if re.search(p, title, re.I))
        if n > hits:
            best, hits = f["name"], n
    return best


def title_traits(t):
    return {"số": bool(re.search(r"\d", t)), "câu hỏi": "?" in t or bool(re.search(r"\b(vì sao|tại sao|làm sao|có nên|là gì|why|how|what)\b", t, re.I)),
            "ngoặc/:": bool(re.search(r"[\[\(:|]", t)), "IN HOA": bool(re.search(r"\b[A-ZÀ-ỸĐ]{4,}\b", t)),
            "bạn/you": bool(re.search(r"\b(bạn|you|your)\b", t, re.I)), "emoji": bool(re.search(r"[\U0001F300-\U0001FAFF]", t))}


def bucket(d):
    if d is None:
        return "?"
    m = d / 60
    return "<4p" if m < 4 else "4-8p" if m < 8 else "8-15p" if m < 15 else "15-30p" if m < 30 else "30p+"


def channel_report(ch, today, a):
    longs, med = scored(ch, today, a.min_age)
    shorts, smed = scored(ch, today, a.min_age, "short")
    allv = ch["videos"]
    print(f"\n== {ch['name']}{' (KÊNH CỦA BẠN)' if ch.get('mine') else ''}  {fmt(ch.get('subscribers'))} sub  {ch['url']}")
    nl = sum(v["kind"] == "long" for v in allv)
    print(f"  {nl} video dài, {len(allv) - nl} Shorts thu thập được"
          + (f"; trung vị view: dài {fmt(med)}" if med else "") + (f", Shorts {fmt(smed)}" if smed else ""))
    if med and ch.get("subscribers"):
        print(f"  view trung vị / sub: {med / ch['subscribers'] * 100:.1f}% (video dài)")
    dated = sorted([v for v in allv if v["kind"] == "long" and v.get("date")], key=lambda v: v["date"])
    if len(dated) >= 3:
        recent = [v for v in dated if age(v, today) <= 90]
        span = max(1, (dt.date.fromisoformat(dated[-1]["date"]) - dt.date.fromisoformat(dated[0]["date"])).days)
        print(f"  nhịp đăng: {len(recent)} video dài trong 90 ngày qua ({len(recent) / 13:.1f}/tuần); "
              f"trung bình {len(dated) / span * 7:.1f}/tuần trên {span} ngày gần nhất thu được (ngày đăng là xấp xỉ)")
    if not longs:
        young = sum(1 for v in allv if v["kind"] == "long" and (age(v, today) or 0) < a.min_age)
        print(f"  (dưới 4 video dài đủ {a.min_age} ngày tuổi: {young} video còn quá mới. Kênh đăng dày thì "
              f"collect lại với --limit lớn hơn, hoặc --min-age nhỏ hơn)")
        return
    by_date = sorted([v for v in longs if v.get("date")], key=lambda v: v["date"])
    if len(by_date) >= 20:
        last, prev = by_date[-10:], by_date[-30:-10]
        r = statistics.median(v["views"] for v in last) / max(1, statistics.median(v["views"] for v in prev))
        trend = "tăng" if r > 1.25 else "giảm" if r < 0.8 else "đi ngang"
        print(f"  xu hướng: 10 video gần nhất có trung vị gấp {r:.2f} lần 20 video trước đó ({trend})")
    b = collections.defaultdict(list)
    for v in longs:
        b[bucket(v.get("duration"))].append(v["mult"])
    order = ["<4p", "4-8p", "8-15p", "15-30p", "30p+", "?"]
    print("  thời lượng:  " + "   ".join(f"{k} n={len(b[k])} x{statistics.median(b[k]):.2f}" for k in order if b[k]))
    traits = collections.defaultdict(lambda: [[], []])
    for v in longs:
        for k, on in title_traits(v["title"]).items():
            traits[k][0 if on else 1].append(v["mult"])
    parts = []
    for k, (yes, no) in traits.items():
        if len(yes) >= 3 and len(no) >= 3:
            parts.append(f"{k} {len(yes)}/{len(longs)} x{statistics.median(yes):.2f} (không: x{statistics.median(no):.2f})")
    if parts:
        print("  tiêu đề:     " + "; ".join(parts))
    print(f"  độ dài tiêu đề trung vị: {statistics.median(len(v['title']) for v in longs):.0f} ký tự")
    if FORMULAS:
        fm = collections.defaultdict(list)
        for v in longs:
            fm[formula(v["title"])].append(v["mult"])
        fs = sorted(((k, len(m), statistics.median(m)) for k, m in fm.items() if len(m) >= 3), key=lambda r: -r[2])
        if fs:
            print("  công thức tiêu đề (n≥3): " + "; ".join(f"{k} n={n} x{m:.2f}" for k, n, m in fs[:6]))
    se = collections.defaultdict(list)
    for v in longs:
        for t in series_of(v["title"]):
            se[t].append(v["mult"])
    srows = sorted(((t, len(m), statistics.median(m)) for t, m in se.items() if len(m) >= 3), key=lambda r: -r[2])
    if srows:
        print("  series/định dạng: " + "; ".join(f"“{t}” n={n} x{m:.2f}" for t, n, m in srows[:6]))
    tp = topics(longs, a.min_topic)
    if tp:
        hot = sorted(tp, key=lambda r: -r[2])[:8]
        cold = sorted(tp, key=lambda r: r[2])[:5]
        print("  chủ đề ăn view (cụm từ trong tiêu đề, n≥%d): " % a.min_topic
              + "; ".join(f"“{t}” n={n} x{m:.2f}" for t, n, m in hot))
        print("  chủ đề yếu: " + "; ".join(f"“{t}” n={n} x{m:.2f}" for t, n, m in cold if m < 1))
    top = sorted(longs, key=lambda v: -v["mult"])[: a.top]
    print("  video vượt trội:")
    for v in top:
        ag = age(v, today)
        print(f"    x{v['mult']:5.1f} {fmt(v['views']):>6}  {bucket(v.get('duration')):>6}  "
              f"{(str(ag) + ' ngày') if ag is not None else '':>9}  {v['title'][:70]}")
    if shorts:
        st = sorted(shorts, key=lambda v: -v["mult"])[:3]
        print("  Shorts vượt trội: " + "; ".join(f"x{v['mult']:.1f} {fmt(v['views'])} {v['title'][:40]}" for v in st))


def cmd_report(a):
    d, today = load(a.file)
    chans = [c for c in d["channels"] if not a.channel or a.channel.lower() in c["name"].lower()]
    if not chans:
        sys.exit("no such channel in the file")
    print(f"Dữ liệu thu ngày {today}. Bội số = view / trung vị của chính kênh (video dài ≥ {a.min_age} ngày tuổi).")
    for ch in chans:
        channel_report(ch, today, a)
    print("\nBội số cho biết video nào vượt kênh; KHÔNG cho biết vì sao. Kiểm bằng transcript (lệnh scripts).")


def cmd_compare(a):
    d, today = load(a.file)
    print(f"{'kênh':<28} {'sub':>6} {'TV view':>7} {'view/sub':>8} {'video/tuần':>10} {'TV dài':>7} {'Shorts':>6}")
    theirs, mine = collections.defaultdict(list), set()
    for ch in d["channels"]:
        longs, med = scored(ch, today, a.min_age)
        dated = [v for v in ch["videos"] if v["kind"] == "long" and v.get("date") and age(v, today) <= 90]
        durs = [v["duration"] for v in ch["videos"] if v["kind"] == "long" and v.get("duration")]
        ns = sum(v["kind"] == "short" for v in ch["videos"])
        vps = f"{med / ch['subscribers'] * 100:.1f}%" if med and ch.get("subscribers") else "?"
        print(f"{(ch['name'][:26] + (' *' if ch.get('mine') else '')):<28} {fmt(ch.get('subscribers')):>6} {fmt(med):>7} "
              f"{vps:>8} {len(dated) / 13:>10.1f} {(f'{statistics.median(durs) / 60:.0f}p' if durs else '?'):>7} {ns:>6}")
        if ch.get("mine"):
            for v in ch["videos"]:
                mine |= tokens(v["title"])
        else:
            for v in longs:
                theirs["__videos__"].append((v, ch["name"]))
    print("  (* = kênh của bạn; TV = trung vị; video/tuần tính trên 90 ngày gần nhất)")
    nomed = [ch["name"] for ch in d["channels"] if not scored(ch, today, a.min_age)[1]]
    if nomed:
        print(f"  ? = chưa đủ 4 video dài trên {a.min_age} ngày tuổi: {', '.join(nomed)}. Collect lại với --limit lớn hơn.")
    vids = theirs.get("__videos__", [])
    owner = {v["id"]: c for v, c in vids}
    df = topic_index([v for v, _ in vids])
    groups = collections.defaultdict(list)
    for t, ids in df.items():
        if len(ids) >= a.min_topic:
            groups[frozenset(ids)].append(t)
    rows = []
    for ids, ts in groups.items():
        phrase = chain(ts)
        rows.append((phrase, len(ids), statistics.median(df[ts[0]].values()), len({owner[i] for i in ids}),
                     any(t in mine for t in ts)))
    rows.sort(key=lambda r: (-(r[3] > 1), -r[2]))
    good = [r for r in rows if r[2] >= 1.3]
    if good:
        print("\nChủ đề vượt trung vị ở kênh đối thủ (cụm từ trong tiêu đề):")
        for t, n, m, nc, done in good[:15]:
            gap = "  <- bạn CHƯA làm" if mine and not done else ""
            print(f"  “{t}”  n={n}  x{m:.2f}  ở {nc} kênh{gap}")
    if not mine:
        print("  (thêm --mine @kenhcuaban khi collect để thấy khoảng trống so với kênh của bạn)")
    print("Cụm từ chỉ là dấu hiệu chủ đề. Mở các video đó, xem chúng thật sự hứa hẹn điều gì.")


# ---------------------------------------------------------------- transcripts

def cmd_transcripts(a):
    d, today = load(a.file)
    os.makedirs(a.out, exist_ok=True)
    picks = []
    for ch in d["channels"]:
        if a.channel and a.channel.lower() not in ch["name"].lower():
            continue
        longs, _ = scored(ch, today, a.min_age)
        if not longs:
            continue
        s = sorted(longs, key=lambda v: -v["mult"])
        picks += [(ch["name"], "top", v) for v in s[: a.top]]
        if a.contrast:
            picks += [(ch["name"], "low", v) for v in s[-a.contrast:]]
    index_path = os.path.join(a.out, "index.json")
    index = json.load(open(index_path, encoding="utf-8")) if os.path.exists(index_path) else {}
    import time
    fetched, limited = 0, 0
    for name, group, v in picks:
        have = glob.glob(os.path.join(a.out, v["id"] + ".*.srt"))
        for attempt in range(2):
            if have:
                break
            if fetched:
                time.sleep(a.sleep)                      # YouTube rate-limits caption downloads
            r = subprocess.run([sys.executable, FETCH, "transcript", v["url"], "--lang", a.lang, "--out", a.out],
                               capture_output=True, text=True)
            fetched += 1
            have = glob.glob(os.path.join(a.out, v["id"] + ".*.srt"))
            out = r.stdout + r.stderr
            if not have and ("rate-limit" in out or "429" in out or "Sign in" in out) and attempt == 0:
                limited += 1
                if limited > 2:
                    sys.exit("YouTube keeps rate-limiting. Stop here, wait 15-30 minutes, then re-run the same "
                             "command: transcripts already saved are skipped.")
                print(f"  rate-limited; waiting {a.sleep * 6}s then retrying once", flush=True)
                time.sleep(a.sleep * 6)
                continue
            break
        if not have:
            msg = (r.stdout + r.stderr).strip().splitlines()
            print(f"  no transcript: {v['title'][:50]} ({msg[-1][:80] if msg else '?'})")
            continue
        index[v["id"]] = {"channel": name, "group": group, "title": v["title"], "views": v["views"],
                          "mult": round(v["mult"], 2), "duration": v.get("duration"), "url": v["url"],
                          "srt": os.path.basename(have[0])}
        print(f"  {group:>3}  x{v['mult']:5.1f}  {name[:20]:<20}  {v['title'][:55]}")
    with open(index_path, "w", encoding="utf-8") as f:
        json.dump(index, f, ensure_ascii=False, indent=1)
    print(f"Wrote {len(index)} transcripts + {index_path}. Next: competitor.py scripts {a.out}")


# ---------------------------------------------------------------- scripts

def read_srt(path):
    cues = []
    with open(path, encoding="utf-8") as f:
        blocks = re.split(r"\n\s*\n", f.read().strip())
    for b in blocks:
        m = re.search(r"(\d+):(\d+):(\d+)[,.](\d+)\s*-->\s*(\d+):(\d+):(\d+)[,.](\d+)", b)
        if not m:
            continue
        g = [int(x) for x in m.groups()]
        s = g[0] * 3600 + g[1] * 60 + g[2] + g[3] / 1000
        e = g[4] * 3600 + g[5] * 60 + g[6] + g[7] / 1000
        text = " ".join(l.strip() for l in b.splitlines()[b.splitlines().index(next(l for l in b.splitlines() if "-->" in l)) + 1:])
        text = re.sub(r"<[^>]+>|\[[^\]]*(music|nhạc|âm nhạc|applause)[^\]]*\]", "", text, flags=re.I).strip()
        if text:
            cues.append((s, e, nfc(text)))
    return cues


SIGNPOSTS = r"\b(thứ nhất|thứ hai|thứ ba|đầu tiên|tiếp theo|cuối cùng|điều thứ|số một|số 1|first|second|third|next|finally|number one)\b"
WEAK_OPEN = r"\b(xin chào|chào mừng|chào các bạn|hello|hi guys|welcome back|trước khi bắt đầu|before we start|đừng quên đăng ký)\b"
CTA = r"\b(đăng ký|subscribe|bấm chuông|nhấn chuông|like và share|để lại bình luận|comment)\b"
TURN = r"\b(nhưng|tuy nhiên|thế nhưng|vậy mà|but|however|yet)\b"
PRON_SELF = r"\b(mình|tôi|tớ|tui|chúng tôi|chúng mình|i|we)\b"
PRON_YOU = r"\b(bạn|các bạn|mọi người|anh em|you)\b"


def analyse(cues, duration=None):
    if not cues:
        return None
    end = duration or cues[-1][1]
    text = " ".join(c[2] for c in cues)
    words = len(text.split())
    speech = sum(e - s for s, e, _ in cues)
    first15 = " ".join(c[2] for c in cues if c[0] < 15)
    first30 = " ".join(c[2] for c in cues if c[0] < 30)
    mins = max(end / 60, 0.1)
    cta = [s for s, _, t in cues if re.search(CTA, t, re.I)]
    sentences = [x for x in re.split(r"(?<=[.!?…])\s+", text) if x.strip()]
    hook_line = re.split(r"(?<=[.!?…])\s+", first15.strip())[0] if first15 else ""
    hs = hookscore.score(hook_line)[1] if (hookscore and hook_line) else None
    return {
        "minutes": end / 60, "wpm": words / max(speech / 60, 0.1),
        "q_first15": "?" in first15 or bool(re.search(r"\b(vì sao|tại sao|làm sao|có bao giờ|bạn có biết|why|what if|have you)\b", first15, re.I)),
        "num_first15": bool(re.search(r"\d", first15)),
        "you_first15": bool(re.search(PRON_YOU, first15, re.I)),
        "weak_open": bool(re.search(WEAK_OPEN, first30, re.I)),
        "cta_first": (cta[0] / end * 100) if cta else None, "cta_n": len(cta),
        "signposts": len(re.findall(SIGNPOSTS, text, re.I)) / mins * 10,
        "turns_pm": len(re.findall(TURN, text, re.I)) / mins,
        "questions_pm": text.count("?") / mins,
        "sent_len": (words / len(sentences)) if len(sentences) > 3 else None,
        "self": len(re.findall(PRON_SELF, text, re.I)), "you": len(re.findall(PRON_YOU, text, re.I)),
        "hook": hook_line[:160], "hook_score": hs, "first30": first30[:420],
    }


def cmd_scripts(a):
    idx_path = os.path.join(a.dir, "index.json")
    index = json.load(open(idx_path, encoding="utf-8")) if os.path.exists(idx_path) else {}
    files = sorted(glob.glob(os.path.join(a.dir, "*.srt")))
    if not files:
        sys.exit(f"no .srt in {a.dir}. Run: competitor.py transcripts ...")
    groups = collections.defaultdict(list)
    for p in files:
        vid = os.path.basename(p).split(".")[0]
        meta = index.get(vid, {"title": vid, "group": "?", "channel": "?", "mult": None})
        r = analyse(read_srt(p), meta.get("duration"))
        if not r:
            continue
        r.update(meta)
        groups[meta.get("group", "?")].append(r)
    for g in ("top", "low", "?"):
        rows = groups.get(g)
        if not rows:
            continue
        label = {"top": "VIDEO VƯỢT TRỘI", "low": "VIDEO YẾU (đối chứng)", "?": "KHÁC"}[g]
        n = len(rows)
        med = lambda k: statistics.median([r[k] for r in rows if r[k] is not None]) if any(r[k] is not None for r in rows) else None
        pct = lambda k: f"{sum(1 for r in rows if r[k])}/{n}"
        print(f"\n== {label}: {n} video")
        print(f"  thời lượng trung vị {med('minutes'):.1f} phút; tốc độ nói {med('wpm'):.0f} từ/phút "
              "(tiếng Việt: mỗi âm tiết là một từ)")
        print(f"  15 giây đầu: có câu hỏi {pct('q_first15')}, có con số {pct('num_first15')}, "
              f"gọi người xem {pct('you_first15')}; mở bằng chào hỏi/giới thiệu kênh {pct('weak_open')}")
        cf = [r["cta_first"] for r in rows if r["cta_first"] is not None]
        print(f"  kêu gọi đăng ký: {len(cf)}/{n} video" + (f", lần đầu ở {statistics.median(cf):.0f}% thời lượng" if cf else ""))
        sl = med("sent_len")
        print(f"  mỗi phút: {med('turns_pm'):.1f} chữ 'nhưng/tuy nhiên', {med('questions_pm'):.1f} câu hỏi; "
              f"đánh số ý (thứ nhất, tiếp theo...): {med('signposts'):.1f} lần/10 phút"
              + (f"; câu dài ~{sl:.0f} từ" if sl else ""))
        s, y = sum(r["self"] for r in rows), sum(r["you"] for r in rows)
        print(f"  xưng hô: ngôi thứ nhất {s} lần, gọi người xem {y} lần (tỉ lệ bạn/mình {y / max(s, 1):.1f})")
        if hookscore:
            hsv = [r["hook_score"] for r in rows if r["hook_score"] is not None]
            if hsv:
                print(f"  điểm câu mở (hookscore, chỉ tham khảo với tiếng Việt): trung vị {statistics.median(hsv):.0f}")
        if not a.no_excerpts:
            print("  30 giây đầu:")
            for r in sorted(rows, key=lambda r: -(r.get("mult") or 0))[: a.excerpts]:
                m = f"x{r['mult']:.1f} " if r.get("mult") else ""
                print(f"   - {m}{r['channel'][:18]} | {r['title'][:60]}")
                print(f"     “{r['first30']}”")
    print("\nĐây là đo đạc trên phụ đề (thường là phụ đề tự động, có thể sai chữ). So nhóm vượt trội với nhóm"
          " yếu để thấy khác biệt; đọc 30 giây đầu để gọi tên kiểu mở đầu theo yt-script/hooks.json.")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("collect"); s.add_argument("channels", nargs="*")
    s.add_argument("--mine", nargs="+", help="your own channel(s), for gap analysis")
    s.add_argument("--limit", type=int, default=100, help="long videos per channel (newest first)")
    s.add_argument("--shorts-limit", type=int, default=50, help="Shorts per channel (0 = skip)")
    s.add_argument("-o", "--output", default="comp.json"); s.add_argument("--force", action="store_true")
    s.set_defaults(fn=cmd_collect)
    for name, fn in (("report", cmd_report), ("compare", cmd_compare)):
        s = sub.add_parser(name); s.add_argument("file")
        s.add_argument("--channel"); s.add_argument("--min-age", type=int, default=14)
        s.add_argument("--min-topic", type=int, default=3, help="min videos per topic phrase")
        s.add_argument("--top", type=int, default=8); s.set_defaults(fn=fn)
    s = sub.add_parser("transcripts"); s.add_argument("file")
    s.add_argument("--top", type=int, default=5); s.add_argument("--contrast", type=int, default=3)
    s.add_argument("--channel"); s.add_argument("--lang", default="vi,en")
    s.add_argument("--min-age", type=int, default=14); s.add_argument("--out", default="comp_tx")
    s.add_argument("--sleep", type=int, default=10, help="seconds between caption downloads (default 10)")
    s.set_defaults(fn=cmd_transcripts)
    s = sub.add_parser("scripts"); s.add_argument("dir")
    s.add_argument("--excerpts", type=int, default=6); s.add_argument("--no-excerpts", action="store_true")
    s.set_defaults(fn=cmd_scripts)
    a = p.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
