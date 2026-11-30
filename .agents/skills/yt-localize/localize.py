#!/usr/bin/env python3
"""localize.py - the file work around translating a video: subtitles that keep their timing,
translated titles/descriptions that keep their chapters, links and hashtags, and dubbed audio
that fits the video.

The translating itself is done by the agent (or a translator). This tool cuts the subtitle into
numbered lines, rebuilds a timed .srt from the translation, and checks everything YouTube is
strict about.

    python3 localize.py export final.vi.srt                      # -> final.vi.lines.json  (to translate)
    python3 localize.py build final.vi.srt final.en.lines.json   # -> final.en.srt  (timing kept, lines wrapped)
    python3 localize.py check-srt final.en.srt --lang en         # reading speed, line length, overlaps
    python3 localize.py meta meta.json --langs en,ja             # -> loc.json template to translate
    python3 localize.py check-meta meta.json loc.json            # chapters, links, hashtags, lengths
    python3 localize.py merge meta.json loc.json                 # write localizations + extra_captions into meta.json
    python3 localize.py audio final.mp4 dub.en.wav               # dubbed track length vs the video

lines.json is [{"i": 1, "text": "..."}, ...]. Translate the text, keep every "i", save it as
<name>.<lang>.lines.json. One subtitle cue in, one cue out: merge or split nothing, or the timing
breaks.
"""
import argparse, json, os, re, shutil, subprocess, sys

# characters per second a viewer can read, and characters per line, by script
LIMITS = {"default": (21, 42), "ja": (13, 16), "zh": (13, 16), "ko": (14, 18), "th": (17, 35)}
TS = re.compile(r"(\d+):(\d+):(\d+)[,.](\d+)\s*-->\s*(\d+):(\d+):(\d+)[,.](\d+)")
CHAPTER = re.compile(r"^\s*\(?(\d{1,2}:)?\d{1,2}:\d{2}\)?\s+\S", re.M)


def read_srt(path):
    with open(path, encoding="utf-8-sig") as f:
        blocks = re.split(r"\n\s*\n", f.read().replace("\r\n", "\n").strip())
    cues = []
    for b in blocks:
        lines = b.split("\n")
        k = next((i for i, l in enumerate(lines) if TS.search(l)), None)
        if k is None:
            continue
        g = [int(x) for x in TS.search(lines[k]).groups()]
        s = g[0] * 3600 + g[1] * 60 + g[2] + g[3] / 1000
        e = g[4] * 3600 + g[5] * 60 + g[6] + g[7] / 1000
        cues.append([s, e, " ".join(l.strip() for l in lines[k + 1:] if l.strip())])
    if not cues:
        sys.exit(f"no subtitle cues in {path}")
    return cues


def ts(t):
    ms = int(round(t * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def lang_of(path, given=None):
    if given:
        return given
    m = re.search(r"\.([a-z]{2,3}(?:-[A-Za-z]+)?)\.(?:lines\.json|srt)$", path)
    return m.group(1) if m else "default"


def limits(lang):
    return LIMITS.get((lang or "").split("-")[0], LIMITS["default"])


def wrap(text, width):
    """Two balanced lines at most; CJK has no spaces, so it is cut by characters."""
    text = " ".join(text.split())
    if len(text) <= width:
        return [text]
    if " " not in text:
        mid = len(text) // 2
        return [text[:mid], text[mid:]]
    words, best = text.split(" "), None
    for i in range(1, len(words)):
        a, b = " ".join(words[:i]), " ".join(words[i:])
        score = max(len(a), len(b))
        if best is None or score < best[0]:
            best = (score, [a, b])
    return best[1]


def out_name(path, lang, suffix):
    base = re.sub(r"\.[a-z]{2,3}(?:-[A-Za-z]+)?\.(srt|lines\.json)$", "", path)
    base = re.sub(r"\.(srt|json)$", "", base)
    return f"{base}.{lang}{suffix}"


# ---------------------------------------------------------------- subtitles

def cmd_export(a):
    cues = read_srt(a.srt)
    out = a.output or re.sub(r"\.srt$", "", a.srt) + ".lines.json"
    with open(out, "w", encoding="utf-8") as f:
        json.dump([{"i": i, "text": c[2]} for i, c in enumerate(cues, 1)], f, ensure_ascii=False, indent=0)
    words = sum(len(c[2].split()) for c in cues)
    print(f"Wrote {out}: {len(cues)} lines, ~{words} words to translate.")
    print(f"Translate each 'text', keep every 'i', save as {out_name(a.srt, '<lang>', '.lines.json')}")


def cmd_build(a):
    cues = read_srt(a.srt)
    with open(a.lines, encoding="utf-8") as f:
        tr = {int(x["i"]): (x.get("text") or "").strip() for x in json.load(f)}
    lang = lang_of(a.lines, a.lang)
    missing = [i for i in range(1, len(cues) + 1) if not tr.get(i)]
    extra = sorted(set(tr) - set(range(1, len(cues) + 1)))
    if missing or extra:
        sys.exit(f"{a.lines} does not match {a.srt} ({len(cues)} cues): "
                 + (f"missing/empty {missing[:15]}" if missing else "") + (f" unknown {extra[:15]}" if extra else ""))
    _, width = limits(lang)
    out = a.output or out_name(a.srt, lang, ".srt")
    if os.path.exists(out) and not a.force:
        sys.exit(f"{out} exists. Use -o or --force.")
    with open(out, "w", encoding="utf-8") as f:
        for i, (s, e, _) in enumerate(cues, 1):
            f.write(f"{i}\n{ts(s)} --> {ts(e)}\n" + "\n".join(wrap(tr[i], width)) + "\n\n")
    print(f"Wrote {out} ({len(cues)} cues, timing from {a.srt})")
    report_srt(out, lang)


def report_srt(path, lang):
    cues = read_srt(path)
    cps_max, width = limits(lang)
    fast, long_, three, overlap, short = [], [], [], [], []
    with open(path, encoding="utf-8-sig") as f:
        raw_blocks = re.split(r"\n\s*\n", f.read().strip())
    for n, (s, e, text) in enumerate(cues, 1):
        dur = max(e - s, 0.001)
        chars = len(text.replace(" ", "")) if lang.split("-")[0] in ("ja", "zh") else len(text)
        if chars / dur > cps_max:
            fast.append((n, chars / dur))
        if dur < 0.7:
            short.append(n)
        if n < len(cues) and cues[n][0] < e - 0.001:
            overlap.append(n)
    for n, b in enumerate(raw_blocks, 1):
        body = [l for l in b.split("\n")[2:] if l.strip()]
        if len(body) > 2:
            three.append(n)
        if any(len(l) > width for l in body):
            long_.append(n)
    print(f"  check: {len(cues)} cues; >{cps_max} ký tự/giây: {len(fast)}; dòng >{width} ký tự: {len(long_)}; "
          f">2 dòng: {len(three)}; chồng giờ: {len(overlap)}; <0,7 giây: {len(short)}")
    for n, v in sorted(fast, key=lambda x: -x[1])[:5]:
        print(f"    cue {n}: {v:.0f} ký tự/giây - viết gọn bản dịch (giữ ý, bỏ chữ thừa)")
    if overlap:
        print(f"    chồng giờ ở cue {overlap[:8]}: sửa trong file gốc")
    return not (overlap or three)


def cmd_check_srt(a):
    ok = report_srt(a.srt, lang_of(a.srt, a.lang))
    sys.exit(0 if ok else 1)


# ---------------------------------------------------------------- titles & descriptions

def cmd_meta(a):
    with open(a.meta, encoding="utf-8") as f:
        m = json.load(f)
    src = {"title": m.get("title", ""), "description": m.get("description", "")}
    langs = [x.strip() for x in a.langs.split(",") if x.strip()]
    out = a.output or os.path.join(os.path.dirname(os.path.abspath(a.meta)), "loc.json")
    tpl = {"_source_language": m.get("language", "?"), "_source": src}
    tpl.update({l: {"title": "", "description": ""} for l in langs})
    with open(out, "w", encoding="utf-8") as f:
        json.dump(tpl, f, ensure_ascii=False, indent=1)
    chapters = len(CHAPTER.findall(src["description"]))
    print(f"Wrote {out} with empty entries for {', '.join(langs)}.")
    print(f"  Translate _source into each. Keep: {chapters} chapter timestamps exactly, every link, hashtags "
          "(translate the word after # only if the hashtag is meant for that language). Title ≤ 100 characters.")


def links(text):
    return sorted(set(re.findall(r"https?://\S+", text)))


def stamps(text):
    """Chapter timestamps at the start of description lines, in order."""
    out = []
    for line in text.splitlines():
        m = re.match(r"\s*\(?((?:\d{1,2}:)?\d{1,2}:\d{2})\)?\s+\S", line)
        if m:
            out.append(m.group(1))
    return out


def lang_issues(m, lang, v):
    src_d = m.get("description", "")
    s_links, s_stamps, s_tags = links(src_d), stamps(src_d), len(re.findall(r"#\w+", src_d))
    t, d = (v.get("title") or "").strip(), v.get("description") or ""
    issues = []
    if not t:
        issues.append("title empty")
    elif len(t) > 100:
        issues.append(f"title {len(t)} chars (max 100)")
    if src_d and not d.strip():
        issues.append("description empty")
    if len(d.encode("utf-8")) > 5000:
        issues.append("description over 5000 bytes")
    if "<" in t + d or ">" in t + d:
        issues.append("contains < or >")
    if s_stamps and stamps(d) != s_stamps:
        issues.append(f"chapters differ: source {s_stamps[:6]}, {lang} {stamps(d)[:6]}")
    lost = [l for l in s_links if l not in d]
    if lost:
        issues.append(f"links missing: {lost[:3]}")
    if s_tags and len(re.findall(r"#\w+", d)) != s_tags:
        issues.append(f"hashtag count {len(re.findall(r'#\w+', d))} vs source {s_tags}")
    if lang == m.get("language"):
        issues.append("same language as the video")
    return issues


def load_pair(a):
    with open(a.meta, encoding="utf-8") as f:
        m = json.load(f)
    with open(a.loc, encoding="utf-8") as f:
        loc = {k: v for k, v in json.load(f).items() if not k.startswith("_")}
    return m, loc


def cmd_check_meta(a):
    m, loc = load_pair(a)
    problems = 0
    for lang, v in loc.items():
        issues = lang_issues(m, lang, v)
        problems += bool(issues)
        print(f"  {lang}: " + ("OK" if not issues else "; ".join(issues)) + f"  | {(v.get('title') or '')[:70]}")
    if not m.get("language"):
        print("  meta.json has no 'language': YouTube needs the video's own language before it accepts translations")
        problems += 1
    sys.exit(1 if problems else 0)


def cmd_merge(a):
    m, loc = load_pair(a)
    if not m.get("language"):
        sys.exit("meta.json needs 'language' (the video's own language) first")
    bad = {k: lang_issues(m, k, v) for k, v in loc.items()}
    bad = {k: v for k, v in bad.items() if v}
    if bad and not a.force:
        for k, v in bad.items():
            print(f"  skipped {k}: {'; '.join(v)}")
        loc = {k: v for k, v in loc.items() if k not in bad}
        if not loc:
            sys.exit("nothing merged (fix the issues above, or --force)")
    m.setdefault("localizations", {}).update({k: {"title": v["title"], "description": v.get("description", "")}
                                              for k, v in loc.items()})
    base = os.path.dirname(os.path.abspath(a.meta))
    cap = m.get("captions")
    if cap:
        for lang in loc:
            p = out_name(cap, lang, ".srt")
            if os.path.isfile(os.path.join(base, p)) or os.path.isfile(p):
                m.setdefault("extra_captions", {})[lang] = p
    with open(a.meta, "w", encoding="utf-8") as f:
        json.dump(m, f, ensure_ascii=False, indent=1)
    print(f"Updated {a.meta}: localizations {sorted(m['localizations'])}"
          + (f", extra_captions {sorted(m.get('extra_captions', {}))}" if m.get("extra_captions") else ""))
    print("  yt-upload sends both with the video. For an uploaded video: upload.py localize VIDEO_ID loc.json")


# ---------------------------------------------------------------- dubbed audio

def duration(path):
    if not shutil.which("ffprobe"):
        sys.exit("ffprobe not found (brew install ffmpeg)")
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                       capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except ValueError:
        sys.exit(f"cannot read {path}")


def cmd_audio(a):
    v, d = duration(a.video), duration(a.audio)
    diff = d - v
    print(f"  video {v:.2f}s, dub {d:.2f}s, lệch {diff:+.2f}s")
    if abs(diff) > 0.5:
        print("  Lệch quá 0,5 giây: YouTube có thể từ chối track hoặc lời lệch hình. Chỉnh độ dài bản lồng tiếng "
              "(atempo trong ffmpeg, tối đa ±5% để giọng không méo), hoặc cắt/đệm im lặng ở cuối.")
        sys.exit(1)
    print("  OK. Track âm thanh nhiều ngôn ngữ chỉ thêm được trong YouTube Studio (Ngôn ngữ > Thêm âm thanh), "
          "API không hỗ trợ.")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("export"); s.add_argument("srt"); s.add_argument("-o", "--output"); s.set_defaults(fn=cmd_export)
    s = sub.add_parser("build"); s.add_argument("srt"); s.add_argument("lines"); s.add_argument("--lang")
    s.add_argument("-o", "--output"); s.add_argument("--force", action="store_true"); s.set_defaults(fn=cmd_build)
    s = sub.add_parser("check-srt"); s.add_argument("srt"); s.add_argument("--lang"); s.set_defaults(fn=cmd_check_srt)
    s = sub.add_parser("meta"); s.add_argument("meta"); s.add_argument("--langs", required=True)
    s.add_argument("-o", "--output"); s.set_defaults(fn=cmd_meta)
    s = sub.add_parser("check-meta"); s.add_argument("meta"); s.add_argument("loc"); s.set_defaults(fn=cmd_check_meta)
    s = sub.add_parser("merge"); s.add_argument("meta"); s.add_argument("loc")
    s.add_argument("--force", action="store_true", help="merge languages that fail the checks too"); s.set_defaults(fn=cmd_merge)
    s = sub.add_parser("audio"); s.add_argument("video"); s.add_argument("audio"); s.set_defaults(fn=cmd_audio)
    a = p.parse_args()
    try:
        a.fn(a)
    except json.JSONDecodeError as e:
        sys.exit(f"invalid JSON ({e.msg} at line {e.lineno}, column {e.colno}). Newlines inside strings must be \\n.")
    except FileNotFoundError as e:
        sys.exit(f"no such file: {e.filename}")


if __name__ == "__main__":
    main()
