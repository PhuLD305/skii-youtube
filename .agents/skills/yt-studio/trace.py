#!/usr/bin/env python3
"""trace.py - do the artifacts of one video still point at each other? (the video counterpart of
AI-DLC's traceability / upstream-coverage checks)

    python3 trace.py work/<slug> --stage kich-ban --type A --title "..."
    python3 trace.py work/<slug> --stage dong-goi --type A --factual

Links checked, by stage:
  kich-ban   title promise (package.md) -> script opening and ending; brief angle -> script
  thiet-ke   every [ON SCREEN] beat has a picture source (prompt, or a geo.py/chart.py file for
             map/chart beats)
  dung       every timeline scene exists; every map/chart file is in the timeline; picture length =
             narration length
  dong-goi   final title still matches the promise the script keeps; every claim source is in the
             description; captions file exists; chapters fit inside the video
  phat-hanh  dung + dong-goi
FAIL lines exit 1 (a broken link); WARN lines are for the reviewers.
"""
import argparse, glob, json, os, re, subprocess, sys

STOP = set("""và của là có không những các một cho với trong được này đã khi thì mà để từ về ra vào lại cũng như nên rồi
sẽ đang bị tại hay hoặc nhưng nếu vì do theo trên dưới sau trước đến tới ở đó đây bạn mình tôi ta họ nó chúng sao thế nào gì
ai bao nhiêu thật video the a an of to in on for and or is are be with how why what who when""".split())
MARK = re.compile(r"\[(?:ON SCREEN|CẢNH|SCENE|HÌNH|HIỆN)\s*:\s*(.*?)\]", re.I | re.S)
MAPCHART = re.compile(r"\b(bản đồ|biểu đồ|đồ thị|lược đồ|map|chart|graph)\b", re.I)
OUT = []


def say(level, msg):
    OUT.append((level, msg))


def cw(text):
    return {w for w in re.findall(r"\w+", (text or "").lower()) if len(w) >= 3 and w not in STOP and not w.isdigit()}


def read(path):
    return open(path, encoding="utf-8").read() if os.path.exists(path) else ""


def script(w):
    text = read(os.path.join(w, "script.md"))
    beats = [" ".join(b.split()) for b in MARK.findall(text)]
    spoken = []
    for line in text.splitlines():
        if line.strip().startswith("#"):
            continue
        spoken += MARK.sub(" ", line).split()
    return spoken, beats


def package_title(w):
    m = re.search(r"^(?:tiêu đề|title)\s*[:：]\s*(.+)$", read(os.path.join(w, "package.md")), re.I | re.M)
    return m.group(1).strip() if m else ""


def angle(w):
    m = re.search(r"##\s+Góc nhìn riêng.*?\n(.*?)(?=\n##\s|\Z)", read(os.path.join(w, "brief.md")), re.S)
    if not m:
        return ""
    body = re.sub(r"Điều video này nói.*?:", "", m.group(1))
    return "" if "(CHƯA VIẾT)" in body else body.strip()


def duration(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                       capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except ValueError:
        return None


def check_script(w, title):
    spoken, beats = script(w)
    if not spoken:
        say("FAIL", "no script.md")
        return
    title = title or package_title(w)
    tk = cw(title)
    if tk:
        opening, ending = cw(" ".join(spoken[:40])), cw(" ".join(spoken[int(len(spoken) * 0.7):]))
        o, e = tk & opening, tk & ending
        if not o and not e:
            say("FAIL", f"title promise “{title}” is in neither the opening (~15 s) nor the ending of script.md")
        elif not o:
            say("WARN", f"title words ({', '.join(sorted(tk))}) are missing from the first ~15 s of script.md")
        else:
            say("OK", f"title promise in opening ({', '.join(sorted(o))})" + (f" and ending ({', '.join(sorted(e))})" if e else ""))
    a = angle(w)
    if a:
        ak = cw(a)
        share = len(ak & cw(" ".join(spoken))) / max(1, len(ak))
        if share < 0.25:
            say("FAIL", f"the brief's own angle is barely in the script ({share:.0%} of its words): “{a[:90]}”")
        else:
            say("OK", f"brief angle reflected in script ({share:.0%} of its words)")
    if not beats:
        say("WARN", "script.md has no [ON SCREEN] beats: nothing to trace pictures against")


def picture_sources(w):
    prompts = 0
    for p in ("prompts.jsonl", "prompts.txt"):
        t = read(os.path.join(w, p))
        if t:
            prompts = len([l for l in t.splitlines() if l.strip()]) if p.endswith("jsonl") else len(re.findall(r"^\[\d+\]", t, re.M))
            break
    files = glob.glob(os.path.join(w, "images", "*"))
    mc = [f for f in files if re.search(r"(map|chart|bando|bieu-do)", os.path.basename(f), re.I)]
    return prompts, mc, files


def check_design(w, typ):
    if typ != "A":
        say("OK", "type Q/S: pictures come from footage")
        return
    _, beats = script(w)
    prompts, mc, _ = picture_sources(w)
    map_beats = [i + 1 for i, b in enumerate(beats) if MAPCHART.search(b)]
    sources = prompts + len(mc)
    if beats and sources < len(beats):
        say("FAIL", f"{len(beats)} [ON SCREEN] beats but only {sources} picture sources ({prompts} prompts + {len(mc)} map/chart files)")
    elif beats:
        say("OK", f"{len(beats)} beats covered by {prompts} prompts + {len(mc)} map/chart files")
    if len(mc) < len(map_beats):
        say("FAIL", f"beats {map_beats} need a map/chart but only {len(mc)} geo.py/chart.py file(s) exist in images/ "
                    "(name them NN_map.png / NN_chart.png)")
    check_voice_vs_script(w)


def check_voice_vs_script(w):
    """the narration must be the current script: after a script fix, the old voice is a broken link."""
    spoken, _ = script(w)
    srt = read(os.path.join(w, "voice.clean.vi.srt"))
    if not spoken or not srt:
        return
    heard = cw(" ".join(l for l in srt.splitlines() if l.strip() and not re.match(r"^\d+$|^\d\d:\d\d", l.strip())))
    words = cw(" ".join(spoken))
    gone = words - heard
    share = 1 - len(gone) / max(1, len(words))
    tts, sm = os.path.join(w, "script.tts.txt"), os.path.join(w, "script.md")
    if os.path.exists(tts) and os.path.getmtime(tts) < os.path.getmtime(sm):
        say("WARN", "script.md is newer than script.tts.txt: was the voice made from the current script? (voice.py prep)")
    if share < 0.6:
        say("FAIL", f"the narration (voice.clean.vi.srt) covers only {share:.0%} of the script's words: "
                    f"record again from the current script.md (missing e.g. {', '.join(sorted(gone)[:6])})")
    else:
        say("OK", f"narration covers {share:.0%} of the script's words")


def check_build(w, typ):
    final = os.path.join(w, "final.mp4")
    fd = duration(final) if os.path.exists(final) else None
    if fd is None:
        say("FAIL", "no readable final.mp4")
        return
    if typ == "A":
        tl_path = os.path.join(w, "timeline.json")
        try:
            tl = json.load(open(tl_path, encoding="utf-8"))
        except Exception:
            say("FAIL", "timeline.json missing or unreadable")
            tl = []
        used = set()
        for x in tl:
            f = os.path.normpath(os.path.join(w, x["file"]))
            used.add(f)
            if not os.path.exists(f):
                say("FAIL", f"timeline scene {x.get('n')} file is gone: {x['file']}")
        _, mc, files = picture_sources(w)
        for f in mc:
            if os.path.normpath(f) not in used:
                say("FAIL", f"map/chart {os.path.basename(f)} is not in the timeline")
        unused = [os.path.basename(f) for f in files if os.path.normpath(f) not in used and f not in mc]
        if unused:
            say("WARN", f"{len(unused)} image(s) not used: {', '.join(unused[:6])}")
        _, beats = script(w)
        if beats and len(tl) < len(beats):
            say("WARN", f"timeline has {len(tl)} scenes for {len(beats)} [ON SCREEN] beats")
        ref = os.path.join(w, "voice.clean.wav")
    elif typ == "Q":
        ref = next((os.path.join(w, n) for n in ("joined.mp4", "raw.cut.mp4") if os.path.exists(os.path.join(w, n))), "")
    else:
        ref = ""
        if not glob.glob(os.path.join(w, "shorts", "*.mp4")):
            say("WARN", "no shorts/*.mp4")
    if ref and os.path.exists(ref):
        rd = duration(ref)
        tol = 0.6 if typ == "A" else 1.0
        if rd and abs(fd - rd) > tol:
            say("FAIL", f"final.mp4 is {fd:.1f}s but {os.path.basename(ref)} is {rd:.1f}s")
        elif rd:
            say("OK", f"final.mp4 {fd:.1f}s matches {os.path.basename(ref)} {rd:.1f}s")
    return fd


def stamps(text):
    out = []
    for line in text.splitlines():
        m = re.match(r"\s*\(?((?:\d{1,2}:)?\d{1,2}:\d{2})\)?\s+\S", line)
        if m:
            parts = [int(p) for p in m.group(1).split(":")]
            s = 0
            for p in parts:
                s = s * 60 + p
            out.append(s)
    return out


def check_package(w, typ, factual, title):
    try:
        meta = json.load(open(os.path.join(w, "meta.json"), encoding="utf-8"))
    except Exception:
        say("FAIL", "meta.json missing or not valid JSON")
        return
    mt, desc = meta.get("title", ""), meta.get("description", "")
    draft = title or package_title(w)
    spoken, _ = script(w)
    if draft and mt and cw(draft) != cw(mt):
        say("WARN", f"title changed from the draft “{draft}” to “{mt}”: does the script still keep this promise?")
        if spoken and not (cw(mt) & cw(" ".join(spoken[:60]))):
            say("FAIL", f"none of the final title's words are in the script opening: “{mt}”")
    if factual:
        led = os.path.join(w, "script.claims.json")
        if not os.path.exists(led):
            say("FAIL", "factual video without script.claims.json")
        else:
            missing = []
            for e in json.load(open(led, encoding="utf-8")):
                if e.get("status") == "cut" or not e.get("source"):
                    continue
                key = e.get("url") or e["source"][:40]
                if key and key.lower() not in desc.lower():
                    missing.append(e["source"][:50])
            missing = sorted(set(missing))
            if missing:
                say("FAIL", f"{len(missing)} claim source(s) not in the description (claims.py sources): {'; '.join(missing[:4])}")
            else:
                say("OK", "every claim source is in the description")
    cap = meta.get("captions")
    if cap and not os.path.exists(cap if os.path.isabs(cap) else os.path.join(w, cap)):
        say("FAIL", f"meta.json captions file not found: {cap}")
    st = stamps(desc)
    if st:
        fd = duration(os.path.join(w, "final.mp4"))
        if st[0] != 0:
            say("FAIL", "chapters must start at 00:00")
        if fd and st[-1] >= fd:
            say("FAIL", f"last chapter starts at {st[-1]}s, after the video ends ({fd:.0f}s)")
        if len(st) >= 1 and st[0] == 0 and (not fd or st[-1] < fd):
            say("OK", f"{len(st)} chapters inside the video")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("workdir"); p.add_argument("--stage", required=True)
    p.add_argument("--type", default="A"); p.add_argument("--title", default="")
    p.add_argument("--factual", action="store_true")
    a = p.parse_args()
    w = a.workdir
    if a.stage == "kich-ban":
        check_script(w, a.title)
    elif a.stage == "thiet-ke":
        check_design(w, a.type)
    elif a.stage == "dung":
        check_build(w, a.type)
    elif a.stage == "dong-goi":
        check_package(w, a.type, a.factual, a.title)
    elif a.stage == "phat-hanh":
        check_build(w, a.type)
        check_package(w, a.type, a.factual, a.title)
    else:
        sys.exit(f"no trace checks for stage {a.stage}")
    for lvl, msg in OUT:
        print(f"  {lvl:<4} {msg}")
    fails = sum(1 for l, _ in OUT if l == "FAIL")
    print(f"trace {a.stage}: {fails} broken link(s), {sum(1 for l, _ in OUT if l == 'WARN')} warning(s)")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
