#!/usr/bin/env python3
"""studio.py - a video lifecycle modelled on AWS AI-DLC: stages with a lead role that produces the
artifacts and independent reviewer roles that judge them, sensors (blocking / advisory, with
timeouts), gates, a bounded adversarial review loop, scopes that set depth, one generated status
file, targeted bounded loop-backs, a learnings ritual, and an audit trail.

  start / where am I
    init <slug> --type A|Q|S [--scope nhanh|chuan|tai-lieu] [--factual] --title ... --thumb ...
    next <slug>                     current stage, what is missing, the next commands
    task <slug> [stage]             the lead's brief: steps, open findings to fix, lessons, diary
    board <slug> | log <slug>       stages x roles | audit trail
  checking
    sense <slug> [stage]            run the stage's sensors (gate mode)
    check-file <path>               advisory sensors for one file (on save)
    review <slug> <stage> <role>    reviewer packet (prompt for an independent sub-agent) + sheet
    gate <slug> [stage]             open / wait for a person / shut, with reasons
  people (never the agent)
    approve <slug> <stage> --by NAME [--accept-open --note] [--override --note] [--word đăng]
    reject  <slug> <stage> --by NAME --reason ...
    skip    <slug> <stage> --by NAME --reason ...      (only stages the scope marks optional)
  going back and learning
    loopback <slug> <stage> --reason ... [--by NAME]  (agent-initiated: max 3 per video)
    learn <slug> <stage> --role R --rule "..." [--all-channels] [--forbid RE | --require RE --file F --first-words N --blocking]
    lesson list [--role R]
    set <slug> key=value ...        title, thumb, factual, scope, url

Files: work/<slug>/STATUS.md (generated, do not edit) and work/<slug>/studio/{state.json, audit.jsonl,
evidence/, reviews/, memory/, sheets/, loopback.md}; lessons.md and learned-sensors.json at the repo
root (this channel) or in ~/.config/yt-skills/ (all channels).
"""
import argparse, datetime as dt, glob, hashlib, json, os, re, shlex, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SKILLS = os.path.dirname(HERE)
ROOT = os.path.dirname(os.path.dirname(SKILLS))
CFG = json.load(open(os.path.join(HERE, "stages.json"), encoding="utf-8"))
USER_DIR = os.path.expanduser("~/.config/yt-skills")
LESSONS = {"channel": os.path.join(ROOT, "lessons.md"), "all": os.path.join(USER_DIR, "lessons.md")}
LEARNED = {"channel": os.path.join(ROOT, "learned-sensors.json"), "all": os.path.join(USER_DIR, "learned-sensors.json")}
NOT_PEOPLE = {"auto", "agent", "ai", "kiro", "claude", "assistant", "bot", "model", "gpt", "llm"}
BOX = {"todo": "[ ]", "in_progress": "[-]", "blocked": "[-]", "awaiting_human": "[?]", "escalated": "[?]",
       "revising": "[R]", "reverify": "[-]", "approved": "[x]", "skipped": "[S]"}
DONE = ("approved", "skipped")


def now():
    return dt.datetime.now().astimezone().isoformat(timespec="seconds")


def wdir(slug):
    return os.path.join(ROOT, "work", slug)


def sdir(slug):
    return os.path.join(wdir(slug), "studio")


# ---------------------------------------------------------------- state

def load(slug):
    p = os.path.join(sdir(slug), "state.json")
    if not os.path.exists(p):
        sys.exit(f"work/{slug} has no studio state. Run: studio.py init {slug} --type A|Q|S")
    st = json.load(open(p, encoding="utf-8"))
    if "scope" not in st:                      # state written by the first version
        st["scope"] = "tai-lieu" if st.get("strict") else CFG["default_scope"][st["type"]]
    st.setdefault("loopbacks", [])
    for s in st["stages"].values():
        if s.get("status") == "reopened":
            s["status"] = "revising"
    return st


def save(st):
    with open(os.path.join(sdir(st["slug"]), "state.json"), "w", encoding="utf-8") as f:
        json.dump(st, f, ensure_ascii=False, indent=1)
    write_status(st)


def audit(slug, event, **kw):
    with open(os.path.join(sdir(slug), "audit.jsonl"), "a", encoding="utf-8") as f:
        f.write(json.dumps({"time": now(), "event": event, **kw}, ensure_ascii=False) + "\n")


def scope(st):
    return CFG["scopes"][st["scope"]]


def stage_list(st):
    return CFG["types"][st["type"]]


def sinfo(st, stage):
    return st["stages"].setdefault(stage, {"status": "todo"})


def status(st, stage):
    return st["stages"].get(stage, {}).get("status", "todo")


def current(st):
    for s in stage_list(st):
        if status(st, s) not in DONE:
            return s
    return None


def gate_kind(st, stage):
    g = CFG["stages"][stage]["gate"]
    if g in ("publish", "none"):
        return g
    return "human" if stage in scope(st)["human_gates"] else "auto"


def review_class(st, stage):
    k = gate_kind(st, stage)
    return scope(st)["review"].get(k, "none") if k in ("auto", "human") else "none"


def reviewers(st, stage):
    sc = CFG["stages"][stage]
    rs = sc.get("core", []) if scope(st)["roles"] == "core" else sc["reviewers"]
    excluded = {sc.get("lead")} | set(sc.get("support", []))
    return [r for r in rs if r not in excluded]


def need_stage(st, stage, allow_done=False):
    order = stage_list(st)
    if stage not in order:
        sys.exit(f"stage must be one of: {', '.join(order)}")
    cur = current(st)
    if cur is None and not allow_done:
        sys.exit("every stage is done")
    if cur and order.index(stage) > order.index(cur):
        sys.exit(f"{stage} comes after {cur}, which is not done yet. Stages run in order.")
    if status(st, stage) in DONE and not allow_done:
        sys.exit(f"{stage} is already {status(st, stage)}. To change it: studio.py loopback {st['slug']} {stage} --reason ...")


def is_person(name):
    return bool(name) and name.strip().lower() not in NOT_PEOPLE


# ---------------------------------------------------------------- artifacts and fingerprints

def fingerprint(path):
    if not os.path.isfile(path):
        return None
    s = os.stat(path)
    if s.st_size < 8 * 1024 * 1024:
        with open(path, "rb") as f:
            return "sha1:" + hashlib.sha1(f.read()).hexdigest()[:16]
    return f"size:{s.st_size}:mtime:{s.st_mtime_ns}"


def matches(slug, spec):
    """'a|b' alternatives, each may be a glob; -> sorted matching relative paths of the first alternative that matches."""
    w = wdir(slug)
    for alt in spec.split("|"):
        hits = sorted(glob.glob(os.path.join(w, alt)))
        hits = [h for h in hits if os.path.isfile(h)]
        if hits:
            return [os.path.relpath(h, w) for h in hits]
    return []


def artifact_specs(st, stage):
    a = CFG["stages"][stage]["artifacts"]
    req = list(a.get("all", [])) + list(a.get(st["type"], []))
    if st.get("factual"):
        req += a.get("factual", [])
    return req, list(a.get("optional", []))


def read_meta(slug):
    p = os.path.join(wdir(slug), "meta.json")
    try:
        return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {}
    except ValueError:
        return {}


def meta_path(slug, p):
    return p if os.path.isabs(p) else os.path.join(wdir(slug), p)


def artifacts(st, stage):
    req, opt = artifact_specs(st, stage)
    have, missing = {}, []
    for spec in req + opt:
        hits = matches(st["slug"], spec)
        for h in hits:
            have[h] = fingerprint(os.path.join(wdir(st["slug"]), h))
        if not hits and spec in req:
            missing.append(spec)
    meta = read_meta(st["slug"])
    if stage in ("dong-goi", "phat-hanh") and meta.get("thumbnail"):
        tp = meta_path(st["slug"], meta["thumbnail"])
        if os.path.exists(tp):
            have[os.path.relpath(tp, wdir(st["slug"]))] = fingerprint(tp)
        else:
            missing.append(meta["thumbnail"])
    return have, missing


# ---------------------------------------------------------------- sensors

def severity(sen, st):
    s = sen.get("severity") or ("blocking" if sen.get("hard") else "advisory")
    if s == "blocking_if_factual":
        return "blocking" if st.get("factual") else "advisory"
    return s


def fill(cmd, st):
    slug = st["slug"]
    meta = read_meta(slug)
    srt = next((os.path.join(wdir(slug), n) for n in ("joined.vi.srt", "voice.clean.vi.srt")
                if os.path.exists(os.path.join(wdir(slug), n))), "")
    vals = {"S": shlex.quote(SKILLS), "W": shlex.quote(wdir(slug)), "title": shlex.quote(st.get("title", "")),
            "thumb": shlex.quote(st.get("thumb", "") or " "), "srt": shlex.quote(srt), "type": st["type"],
            "factual_flag": "--factual" if st.get("factual") else "",
            "meta_title": shlex.quote(meta.get("title", st.get("title", ""))),
            "thumbnail": shlex.quote(meta_path(slug, meta["thumbnail"]) if meta.get("thumbnail") else "")}
    return re.sub(r"\{(\w+)\}", lambda m: vals[m.group(1)], cmd)


def not_applicable(sen, st):
    w = wdir(st["slug"])
    if sen.get("type") and sen["type"] != st["type"]:
        return "not for this video type"
    for n in sen.get("needs", []):
        if not os.path.exists(os.path.join(w, n)):
            return f"missing {n}"
    if sen.get("needs_any") and not any(os.path.exists(os.path.join(w, n)) for n in sen["needs_any"]):
        return "missing " + " / ".join(sen["needs_any"])
    for k in sen.get("needs_state", []):
        if not st.get(k):
            return f"state has no {k} (studio.py set {st['slug']} {k}=...)"
    for k in sen.get("needs_meta", []):
        if not read_meta(st["slug"]).get(k):
            return f"meta.json has no {k}"
    return None


def load_learned():
    out = []
    for tier, p in LEARNED.items():
        if os.path.exists(p):
            try:
                for x in json.load(open(p, encoding="utf-8")):
                    out.append(dict(x, tier=tier))
            except ValueError:
                pass
    return out


def learned_sensors(stage):
    return [{"id": "learned:" + x["id"], "roles": [x.get("role", "dao-dien")], "severity": x.get("severity", "advisory"),
             "needs": [x["file"]], "fire_on": ["gate", "write"], "learned": x} for x in load_learned() if x.get("stage") == stage]


def run_learned(x, st):
    path = os.path.join(wdir(st["slug"]), x["file"])
    text = open(path, encoding="utf-8").read()
    if x.get("first_words"):
        text = " ".join(re.sub(r"\[[^\]]*\]", " ", text).split()[: int(x["first_words"])])
    rx = re.compile(x["forbid"] if x.get("forbid") else x["require"], re.I | re.M)
    m = rx.search(text)
    scope_txt = f"first {x['first_words']} words of " if x.get("first_words") else ""
    if x.get("forbid") and m:
        return 1, f"{x['message']} — found “{m.group(0)[:60]}” in {scope_txt}{x['file']} (learned {x.get('origin', '')})"
    if x.get("require") and not m:
        return 1, f"{x['message']} — not found in {scope_txt}{x['file']} (learned {x.get('origin', '')})"
    return 0, f"ok: {x['message']}"


def internal(kind, st):
    slug, w = st["slug"], wdir(st["slug"])
    if kind == "prompts":
        p = (matches(slug, "prompts.jsonl|prompts.txt") or [None])[0]
        if not p:
            return 1, "no prompts.txt / prompts.jsonl"
        text = open(os.path.join(w, p), encoding="utf-8").read()
        blocks = [b for b in re.split(r"\n\s*\n", text) if b.strip()] if p.endswith(".txt") else text.splitlines()
        styles = sorted(set(re.findall(r'"style":\s*"([^"]+)"', text)))
        maps = [i + 1 for i, b in enumerate(blocks) if re.search(r"\b(map|bản đồ|chart|biểu đồ|graph|infographic)\b", b, re.I)]
        text_req = [i + 1 for i, b in enumerate(blocks) if re.search(r"\b(text reading|caption saying|with the words|chữ ghi)\b", b, re.I)]
        lines = [f"{len(blocks)} prompts in {p}" + (f", styles: {', '.join(styles)}" if styles else "")]
        code = 0
        if maps:
            lines.append(f"prompts {maps[:10]} ask the image model for a map/chart: maps and charts come from geo.py/chart.py")
            code = 1
        if text_req:
            lines.append(f"prompts {text_req[:10]} ask for lettering in the image: AI renders text wrongly; add it in the edit")
        return code, "\n".join(lines)
    if kind == "images":
        imgs = sorted(f for f in glob.glob(os.path.join(w, "images", "*")) if f.lower().endswith((".png", ".jpg", ".jpeg", ".webp")))
        if not imgs:
            return 0, "no images/ yet (sample images are reviewed at Dừng 1)"
        sheet = image_sheet(slug, imgs[:12])
        return 0, f"{len(imgs)} images; sheet: {sheet}" if sheet else f"{len(imgs)} images"
    if kind == "assets":
        p = os.path.join(w, "assets.md")
        if not os.path.exists(p):
            return 1, "no assets.md: list every image, clip, music track, font with source and licence"
        n = len([l for l in open(p, encoding="utf-8") if l.strip().startswith(("-", "*", "|"))])
        return 0, f"assets.md has {n} entries"
    if kind.startswith("contact:"):
        f = os.path.join(w, kind.split(":", 1)[1])
        if not os.path.exists(f):
            return 0, f"no {os.path.basename(f)} yet"
        sheet = contact_sheet(slug, f)
        return (0, f"contact sheet: {sheet} (one frame per scene, or 12 spread over the video)") if sheet else (1, "could not make a contact sheet")
    return 1, f"unknown internal sensor {kind}"


def contact_sheet(slug, video):
    out_dir = os.path.join(sdir(slug), "sheets")
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, os.path.splitext(os.path.basename(video))[0] + ".sheet.jpg")
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", video],
                       capture_output=True, text=True)
    try:
        dur = float(r.stdout.strip())
    except ValueError:
        return None
    times = []
    tl = os.path.join(wdir(slug), "timeline.json")
    if os.path.basename(video) == "final.mp4" and os.path.exists(tl):
        try:
            times = [(x["start"] + x["end"]) / 2 for x in json.load(open(tl, encoding="utf-8"))][:24]
        except Exception:
            times = []
    if not times:
        times = [(i + 0.5) * dur / 12 for i in range(12)]
    tmp = os.path.join(out_dir, ".frames")
    os.makedirs(tmp, exist_ok=True)
    frames = []
    for i, t in enumerate(times):
        f = os.path.join(tmp, f"{i:03d}.png")
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{min(t, dur - 0.05):.2f}", "-i", video,
                        "-frames:v", "1", "-vf", "scale=480:270:force_original_aspect_ratio=decrease,pad=480:290:(ow-iw)/2:0:black",
                        f], capture_output=True)
        if os.path.exists(f):
            frames.append((f, t))
    if not frames:
        return None
    cols, rows = 4, -(-len(frames) // 4)
    try:
        from PIL import Image, ImageDraw
        sheet = Image.new("RGB", (cols * 486, rows * 296), "black")
        d = ImageDraw.Draw(sheet)
        for i, (f, t) in enumerate(frames):
            x, y = (i % cols) * 486, (i // cols) * 296
            sheet.paste(Image.open(f), (x, y))
            d.text((x + 6, y + 274), f"{int(t // 60)}:{int(t % 60):02d}  #{i + 1}", fill=(230, 230, 230))
        sheet.save(out, quality=85)
    except ImportError:
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", os.path.join(tmp, "%03d.png"), "-vf",
                        f"tile={cols}x{rows}:padding=6:color=black", "-frames:v", "1", out], capture_output=True)
    for f, _ in frames:
        os.remove(f)
    os.rmdir(tmp)
    return os.path.relpath(out, wdir(slug)) if os.path.exists(out) else None


def image_sheet(slug, files):
    out_dir = os.path.join(sdir(slug), "sheets")
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, "images.sheet.jpg")
    args, n = [], len(files)
    for f in files:
        args += ["-i", f]
    graph = "".join(f"[{i}:v]scale=480:270:force_original_aspect_ratio=decrease,pad=480:270:(ow-iw)/2:(oh-ih)/2[v{i}];" for i in range(n))
    cols = min(4, n)
    layout = "|".join(f"{(i % cols) * 480}_{(i // cols) * 270}" for i in range(n))
    graph += "".join(f"[v{i}]" for i in range(n)) + (f"xstack=inputs={n}:layout={layout}:fill=black" if n > 1 else "null")
    r = subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y"] + args + ["-filter_complex", graph, "-frames:v", "1", out],
                       capture_output=True, text=True)
    return os.path.relpath(out, wdir(slug)) if r.returncode == 0 else None


def run_one(sen, st, mode):
    sev = "advisory" if mode == "write" else severity(sen, st)    # on-write runs are advisory (as in AI-DLC)
    rec = {"id": sen["id"], "roles": sen["roles"], "severity": sev, "time": now()}
    skip = not_applicable(sen, st)
    if skip:
        rec.update(status="skipped", reason=skip)
        if sev == "blocking" and skip.startswith("missing") and not sen.get("optional"):
            rec["status"] = "fail"                 # a blocking check needs a verified pass
        return rec
    if sen.get("learned"):
        code, out = run_learned(sen["learned"], st)
        cmd = "(learned) " + sen["learned"]["id"]
    elif sen.get("internal"):
        code, out = internal(sen["internal"], st)
        cmd = "(internal) " + sen["internal"]
    else:
        cmd = fill(sen["cmd"], st)
        try:
            p = subprocess.run(cmd, shell=True, capture_output=True, text=True, cwd=wdir(st["slug"]), timeout=sen.get("timeout", 600))
            code, out = p.returncode, p.stdout + ("\n" + p.stderr if p.stderr.strip() else "")
        except subprocess.TimeoutExpired:
            code, out = 124, f"timed out after {sen.get('timeout', 600)}s"
    lines = [l for l in out.strip().splitlines() if l.strip()]
    rec.update(status="pass" if code == 0 else "fail", exit=code, cmd=cmd,
               output="\n".join(lines[:60]) + (f"\n... ({len(lines) - 60} more lines)" if len(lines) > 60 else ""))
    return rec


def sensors_of(stage):
    return CFG["stages"][stage]["sensors"] + learned_sensors(stage)


def run_sensors(st, stage):
    res = [run_one(s, st, "gate") for s in sensors_of(stage) if "gate" in s.get("fire_on", ["gate"])]
    have, missing = artifacts(st, stage)
    ev = {"stage": stage, "time": now(), "artifacts": have, "missing": missing, "sensors": res}
    os.makedirs(os.path.join(sdir(st["slug"]), "evidence"), exist_ok=True)
    with open(os.path.join(sdir(st["slug"]), "evidence", f"{stage}.json"), "w", encoding="utf-8") as f:
        json.dump(ev, f, ensure_ascii=False, indent=1)
    for r in res:
        if r["status"] == "fail":
            audit(st["slug"], "sensor_failed", stage=stage, sensor=r["id"], severity=r["severity"])
    return ev


def load_evidence(slug, stage):
    p = os.path.join(sdir(slug), "evidence", f"{stage}.json")
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else None


def print_evidence(ev):
    print(f"Evidence for {ev['stage']}: " + (", ".join(ev["artifacts"]) or "no artifacts") + (f"; missing {', '.join(ev['missing'])}" if ev["missing"] else ""))
    for s in ev["sensors"]:
        first = (s.get("output") or s.get("reason") or "").splitlines()
        print(f"  {s['id']:<14} {s['status']:<8} {s['severity'][:5]:<6} {first[-1][:100] if first else ''}")


# ---------------------------------------------------------------- reviews

def review_path(slug, stage, role):
    return os.path.join(sdir(slug), "reviews", f"{stage}.{role}.md")


def packet_path(slug, stage, role):
    return os.path.join(sdir(slug), "reviews", f"{stage}.{role}.packet.md")


def parse_review(path):
    if not os.path.exists(path):
        return None
    text = open(path, encoding="utf-8").read()
    g = lambda rx: (re.search(rx, text, re.M) or [None, None])[1]
    fp = {}
    blk = re.search(r"<!-- artifacts\n(.*?)\n-->", text, re.S)
    if blk:
        for line in blk.group(1).splitlines():
            k, _, v = line.partition(" = ")
            if k.strip():
                fp[k.strip()] = v.strip()
    return {"verdict": g(r"^VERDICT:\s*(PASS|CHANGES|BLOCK)\b"), "dispatch": g(r"^DISPATCH:\s*(subagent|inline)\b"),
            "round": int(g(r"^ROUND:\s*(\d+)") or 1), "artifacts": fp,
            "findings": re.findall(r"^- \[(P[123])\]\s*(.+)$", text, re.M), "text": text}


def eff_round(st, stage, role, rv):
    return rv["round"] - sinfo(st, stage).get("round_base", {}).get(role, 0)


def lessons_for(role):
    out = []
    for tier, p in LESSONS.items():
        if os.path.exists(p):
            for line in open(p, encoding="utf-8"):
                m = re.match(r"^- \[(\w[\w-]*)\]\s*(.+)$", line.strip())
                if m and m.group(1) in (role, "all"):
                    out.append(m.group(2) + ("" if tier == "channel" else " (mọi kênh)"))
    return out


def cmd_review(a):
    st = load(a.slug)
    need_stage(st, a.stage)
    rs = reviewers(st, a.stage)
    if a.role not in rs:
        sys.exit(f"{a.role} does not review {a.stage} in scope {st['scope']}. Reviewers: {', '.join(rs) or '(none)'}"
                 + (f"; {CFG['stages'][a.stage]['lead']} is the lead (no one reviews their own work)" if a.role == CFG['stages'][a.stage].get('lead') else ""))
    have, missing = artifacts(st, a.stage)
    ev = load_evidence(a.slug, a.stage)
    if ev is None or ev["artifacts"] != have:
        ev = run_sensors(st, a.stage)
    p = review_path(a.slug, a.stage, a.role)
    old = parse_review(p)
    rnd = 1
    prior = []
    if old:
        if old["verdict"] and old["artifacts"] == have and not a.force:
            sys.exit(f"{os.path.relpath(p, ROOT)} is current ({old['verdict']}, round {old['round']}). --force for a new round.")
        if old["verdict"]:
            rnd = old["round"] + 1
            prior = old["findings"]
            os.replace(p, p.replace(".md", f".r{old['round']}.md"))
        else:
            rnd = old["round"]
    cls = review_class(st, a.stage)
    maxr = scope(st)["max_rounds"]
    eff = rnd - sinfo(st, a.stage).get("round_base", {}).get(a.role, 0)
    if cls == "adversarial" and eff > maxr:
        sys.exit(f"{a.role} already reviewed {a.stage} {maxr} times. The gate escalates to a person; "
                 f"only a person's reject (studio.py reject) starts a new review budget.")
    if cls == "advisory" and eff > 1 and not a.force:
        sys.exit(f"advisory review: one pass, the person decides at the gate. A person's reject starts a new pass.")
    os.makedirs(os.path.dirname(p), exist_ok=True)
    role = CFG["roles"][a.role]
    mine = [s for s in ev["sensors"] if a.role in s["roles"]]
    w = wdir(a.slug)
    # ---- the sheet the reviewer fills in
    S = [f"# Duyệt: {CFG['stages'][a.stage]['name']} — {role['name']} — vòng {rnd}", "",
         f"Video `{a.slug}` · loại {st['type']} · phạm vi {st['scope']} · kiểu duyệt {cls}", "",
         "## Nhận xét", "", "(chưa có)", "", "## Kết luận", "",
         "VERDICT: ", "DISPATCH: ", f"ROUND: {rnd}", "", "<!-- artifacts"] + [f"{k} = {v}" for k, v in have.items()] + ["-->"]
    with open(p, "w", encoding="utf-8") as f:
        f.write("\n".join(S) + "\n")
    # ---- the packet: the complete prompt for an independent reviewer
    sheets = sorted(glob.glob(os.path.join(sdir(a.slug), "sheets", "*.jpg")))
    P = [f"# Bạn là {role['name']} — duyệt độc lập giai đoạn “{CFG['stages'][a.stage]['name']}” của video `{a.slug}`", "",
         "Bạn là người duyệt, không phải người làm. Bạn đánh giá file, không đánh giá ý định của người làm.", "",
         "## Luật độc lập (bắt buộc)", "",
         f"- KHÔNG đọc `{os.path.join(w, 'studio', 'memory')}/` (nhật ký của người làm) và KHÔNG đọc phiếu duyệt của vai khác trong `{os.path.join(w, 'studio', 'reviews')}/`.",
         "- KHÔNG sửa file nào của video. Chỉ ghi vào phiếu duyệt của bạn (đường dẫn ở cuối).",
         "- Chỉ ghi điều thấy được trong file, có vị trí (file:dòng hoặc mm:ss). Không đoán.", "",
         "## Việc của bạn", "",
         f"1. Đọc danh mục kiểm của vai: `{os.path.join(HERE, role['file'])}` — phần “{CFG['stages'][a.stage]['name']}”.",
         "2. Xem các file thật:"]
    P += [f"   - `{os.path.join(w, k)}`" for k in have]
    P += [f"   - ảnh tổng hợp: `{s}`" for s in sheets]
    if missing:
        P.append(f"   - THIẾU: {', '.join(missing)}")
    P += ["3. Bằng chứng tự động của vai này (cảm biến chạy lúc " + ev["time"][:16] + "):", ""]
    for s in mine:
        P.append(f"### {s['id']}: {s['status'].upper()} ({s['severity']})" + (f" — {s.get('reason')}" if s.get("reason") else ""))
        if s.get("output"):
            P += ["```", s["output"][:3000], "```"]
    if not mine:
        P.append("(không có cảm biến cho vai này: duyệt bằng cách xem file)")
    les = lessons_for(a.role)
    if les:
        P += ["", "4. Luật rút ra từ các video trước, áp dụng cho vai này:"] + [f"   - {x}" for x in les]
    if prior:
        P += ["", f"5. Đây là vòng {rnd}. Phát hiện vòng trước của bạn — kiểm từng cái đã được sửa chưa:"]
        P += [f"   - [{lv}] {t}" for lv, t in prior]
    P += ["", "## Ghi kết quả", "",
          f"Sửa file `{p}`:",
          "- thay “(chưa có)” dưới “## Nhận xét” bằng các dòng `- [P1|P2|P3] vị trí: vấn đề → cách sửa`",
          "  (P1 = phải sửa trước khi qua bước; P2 = nên sửa; P3 = gợi ý). Không có phát hiện thì ghi `- (không có phát hiện)`.",
          "- điền `VERDICT: PASS` (không còn P1), `CHANGES` (sửa rồi duyệt lại) hoặc `BLOCK` (không được làm tiếp).",
          "- điền `DISPATCH: subagent` nếu bạn là một agent riêng được giao packet này; `inline` nếu bạn là chính agent đã làm ra file.",
          "- giữ nguyên dòng ROUND và khối `<!-- artifacts -->`.",
          "", "Trả lời cuối cùng một dòng: VERDICT và số phát hiện P1/P2/P3."]
    with open(packet_path(a.slug, a.stage, a.role), "w", encoding="utf-8") as f:
        f.write("\n".join(P) + "\n")
    audit(a.slug, "review_dispatched", stage=a.stage, role=a.role, round=rnd, review_class=cls)
    need = scope(st)["dispatch"] == "subagent"
    print(f"Round {rnd} for {role['name']} ({cls}).\n  sheet:  {os.path.relpath(p, ROOT)}\n  packet: {os.path.relpath(packet_path(a.slug, a.stage, a.role), ROOT)}")
    print("  " + ("Dispatch a SEPARATE sub-agent with the packet as its complete prompt (scope requires DISPATCH: subagent)."
                  if need else "Scope allows an inline review: follow the packet yourself and write DISPATCH: inline."))


# ---------------------------------------------------------------- gate

def evaluate(st, stage):
    have, missing = artifacts(st, stage)
    ev = run_sensors(st, stage)
    hard, soft, notes, roles = [], [], [], {}
    order = stage_list(st)
    for prev in order[:order.index(stage)]:
        info = st["stages"].get(prev, {})
        if info.get("status") != "approved":
            continue
        for name, fp in (info.get("artifacts") or {}).items():
            if fingerprint(os.path.join(wdir(st["slug"]), name)) != fp:
                hard.append(f"{name} changed after '{CFG['stages'][prev]['name']}' was approved: "
                            f"studio.py loopback {st['slug']} {prev} --reason ...")
    if missing:
        hard.append("missing artifacts: " + ", ".join(missing))
    for s in ev["sensors"]:
        if s["status"] == "fail":
            msg = f"sensor {s['id']} failed" + (f" ({s.get('reason')})" if s.get("reason") else "")
            (hard if s["severity"] == "blocking" else notes).append(msg)
    cls, maxr = review_class(st, stage), scope(st)["max_rounds"]
    need_sub = scope(st)["dispatch"] == "subagent"
    for r in reviewers(st, stage):
        name = CFG["roles"][r]["name"]
        rv = parse_review(review_path(st["slug"], stage, r))
        if rv is None:
            roles[r] = "missing"; hard.append(f"{name}: no review")
            continue
        n = eff_round(st, stage, r, rv)
        if not rv["verdict"]:
            roles[r] = "open"; hard.append(f"{name}: review not written yet")
        elif rv["artifacts"] != have:
            roles[r] = "stale"; hard.append(f"{name}: files changed after the review (new round needed)")
        elif rv["verdict"] == "PASS" and any(lv == "P1" for lv, _ in rv["findings"]):
            roles[r] = "invalid"; hard.append(f"{name}: PASS with a P1 finding is not valid")
        elif need_sub and rv["dispatch"] != "subagent":
            roles[r] = "not-independent"; hard.append(f"{name}: scope {st['scope']} needs an independent reviewer (DISPATCH: subagent), got {rv['dispatch'] or 'nothing'}")
        elif rv["verdict"] == "BLOCK":
            roles[r] = "BLOCK"; hard.append(f"{name}: BLOCK")
        elif rv["verdict"] == "CHANGES":
            open_f = [f"[{lv}] {t}" for lv, t in rv["findings"] if lv in ("P1", "P2")]
            if cls == "adversarial" and n < maxr:
                roles[r] = f"CHANGES r{n}/{maxr}"; hard.append(f"{name}: CHANGES (round {n}/{maxr}) — the lead fixes, then a new review round")
            else:
                roles[r] = f"CHANGES r{n}" + (" (escalated)" if cls == "adversarial" else "")
                soft.append(f"{name}: " + ("still CHANGES after the last round" if cls == "adversarial" else "CHANGES (advisory)")
                            + (": " + "; ".join(open_f[:3]) if open_f else ""))
        else:
            roles[r] = f"PASS r{n}"
    return hard, soft, notes, roles, ev, have


def approve(st, stage, by, note, **extra):
    have, _ = artifacts(st, stage)
    keep = {k: v for k, v in sinfo(st, stage).items() if k in ("rejections", "round_base")}
    st["stages"][stage] = {"status": "approved", "by": by, "time": now(), "note": note, "artifacts": have, **keep,
                           **({"accepted_open": extra["accepted_open"]} if extra.get("accepted_open") else {})}
    save(st)
    audit(st["slug"], "approved", stage=stage, by=by, note=note, **extra)


def cmd_gate(a):
    st = load(a.slug)
    stage = a.stage or current(st)
    if not stage:
        sys.exit("all stages done")
    need_stage(st, stage)
    hard, soft, notes, roles, ev, have = evaluate(st, stage)
    sc, kind = CFG["stages"][stage], gate_kind(st, stage)
    print(f"{sc['name']} ({stage}) — {sc['agents_md']} — cổng {kind}, duyệt {review_class(st, stage)}, phạm vi {st['scope']}")
    for s in ev["sensors"]:
        print(f"  sensor {s['id']:<14} {s['status']:<8} {s['severity'][:5]}" + (f"  {s.get('reason', '')}" if s["status"] == "skipped" else ""))
    for r, v in roles.items():
        print(f"  review {CFG['roles'][r]['name']:<20} {v}")
    info = sinfo(st, stage)
    if hard:
        info["status"] = "blocked" if any("BLOCK" in h for h in hard) else ("revising" if info.get("status") == "revising" else "in_progress")
        save(st)
        audit(a.slug, "gate_shut", stage=stage, problems=hard)
        print("GATE SHUT:\n  - " + "\n  - ".join(hard))
        if notes:
            print("  advisory:\n    - " + "\n    - ".join(notes))
        sys.exit(1)
    prev = info.get("prev_approval")
    if info.get("status") == "reverify" and prev and prev.get("artifacts") == have and set(soft) <= set(prev.get("accepted_open", [])):
        approve(st, stage, prev["by"], "re-verified after loop-back: files and reviews unchanged", reverified=True)
        print(f"GATE OPEN: {stage} re-verified (unchanged since {prev['by']} approved it). Next: {current(st) or 'done'}")
        return
    if soft or kind in ("human", "publish"):
        info["status"] = "escalated" if any("last round" in x for x in soft) else "awaiting_human"
        save(st)
        audit(a.slug, "gate_ready" if not soft else "escalated", stage=stage, open=soft)
        print(f"WAITING FOR A PERSON: {sc['gate_note'] if kind in ('human', 'publish') else 'reviewers left open findings'}.")
        for x in soft + notes:
            print(f"  - {x}")
        flags = (' --word "đăng"' if kind == "publish" else "") + (' --accept-open --note "..."' if soft else "")
        print(f"  Show the person the files, the review sheets and the points above. On their explicit yes:\n"
              f"    studio.py approve {a.slug} {stage} --by \"<tên người>\"{flags}\n"
              f"  If they want changes: studio.py reject {a.slug} {stage} --by \"<tên>\" --reason \"...\"")
        return
    approve(st, stage, "auto", "every reviewer PASS, blocking sensors pass")
    print(f"GATE OPEN: {stage} approved automatically. Next: {current(st) or 'done'}")
    if notes:
        print("  advisory (did not stop the gate):\n    - " + "\n    - ".join(notes))


def learning_prompt(st, stage):
    info = sinfo(st, stage)
    corrected = info.get("rejections") or any((parse_review(review_path(st["slug"], stage, r)) or {}).get("round", 1) > 1
                                              for r in reviewers(st, stage))
    if corrected:
        print("  Learnings ritual: this stage was corrected. Ask the person, in their words, whether the correction should apply\n"
              "  next time. If yes: studio.py learn " + f"{st['slug']} {stage} --role <vai> --rule \"...\" [--forbid REGEX --file F]")


def cmd_approve(a):
    st = load(a.slug)
    need_stage(st, a.stage)
    kind = gate_kind(st, a.stage)
    if not is_person(a.by):
        sys.exit("--by must be the name of the person who said yes; agents do not approve gates.")
    if kind == "publish" and (a.word or "").strip().lower() != "đăng":
        sys.exit('Publishing needs the person\'s explicit word: --word "đăng"')
    hard, soft, _, _, _, _ = evaluate(st, a.stage)
    if hard:
        if not a.override:
            sys.exit("Cannot approve, the gate is shut:\n  - " + "\n  - ".join(hard))
        if not a.note:
            sys.exit("--override needs --note with the person's reason (it goes into the audit)")
        if kind == "publish":
            sys.exit("Blocking problems cannot be overridden at publishing. Fix them.")
        audit(a.slug, "override", stage=a.stage, by=a.by, problems=hard, note=a.note)
    if soft and not a.accept_open:
        sys.exit("Open findings remain:\n  - " + "\n  - ".join(soft) + "\nThe person can accept them: --accept-open --note \"why\"; or reject.")
    if soft:
        if not a.note:
            sys.exit("--accept-open needs --note")
        audit(a.slug, "open_findings_accepted", stage=a.stage, by=a.by, findings=soft, note=a.note)
    approve(st, a.stage, a.by, a.note or "", **({"accepted_open": soft} if soft else {}))
    print(f"{a.stage} approved by {a.by}. Next: {current(st) or 'done'}")
    learning_prompt(st, a.stage)
    if kind == "publish":
        print("  Now, and only now: yt-upload/upload.py upload final.mp4 --meta meta.json --yes")


def cmd_reject(a):
    st = load(a.slug)
    need_stage(st, a.stage)
    if not is_person(a.by):
        sys.exit("--by must be a person")
    info = sinfo(st, a.stage)
    info.setdefault("rejections", []).append({"by": a.by, "reason": a.reason, "time": now()})
    base = info.setdefault("round_base", {})
    for r in reviewers(st, a.stage):           # a person's request starts a new review budget
        rv = parse_review(review_path(a.slug, a.stage, r))
        if rv:
            base[r] = rv["round"]
    info["status"] = "revising"
    save(st)
    audit(a.slug, "gate_rejected", stage=a.stage, by=a.by, reason=a.reason)
    print(f"{a.stage} → [R] revising. Lead: fix “{a.reason}” (studio.py task {a.slug} {a.stage}), then new review rounds, then gate.")
    print("  Learnings ritual: after the fix, ask whether this correction applies to future videos (studio.py learn ...).")


def cmd_skip(a):
    st = load(a.slug)
    need_stage(st, a.stage)
    if not is_person(a.by):
        sys.exit("--by must be a person")
    if a.stage not in scope(st)["optional"]:
        sys.exit(f"{a.stage} is not optional in scope {st['scope']} (optional: {', '.join(scope(st)['optional']) or 'none'})")
    st["stages"][a.stage] = {"status": "skipped", "by": a.by, "time": now(), "reason": a.reason}
    save(st)
    audit(a.slug, "stage_skipped", stage=a.stage, by=a.by, reason=a.reason)
    print(f"{a.stage} → [S] skipped ({a.reason}). Next: {current(st) or 'done'}")


def cmd_loopback(a):
    st = load(a.slug)
    order = stage_list(st)
    if a.stage not in order:
        sys.exit(f"stage must be one of: {', '.join(order)}")
    if status(st, a.stage) not in DONE:
        sys.exit(f"{a.stage} is not done; just keep working on it")
    human = is_person(a.by) if a.by else False
    counted = [x for x in st["loopbacks"] if x.get("counted")]
    if not human and len(counted) >= CFG["max_loopbacks"]:
        sys.exit(f"{len(counted)} agent-initiated loop-backs already (max {CFG['max_loopbacks']}). Stop and ask the person; "
                 f"a person-directed loop-back (--by NAME) is not counted.")
    rec = {"to": a.stage, "from": current(st), "reason": a.reason, "by": a.by or "agent", "counted": not human, "time": now()}
    st["loopbacks"].append(rec)
    info = sinfo(st, a.stage)
    info["status"] = "revising"
    info["prev_approval"] = {k: info.pop(k) for k in ("by", "time", "note") if k in info}
    info["round_base"] = {r: (parse_review(review_path(a.slug, a.stage, r)) or {"round": 0})["round"] for r in reviewers(st, a.stage)}
    for later in order[order.index(a.stage) + 1:]:
        li = st["stages"].get(later, {})
        if li.get("status") == "approved":
            st["stages"][later] = {"status": "reverify", "prev_approval": {k: li[k] for k in ("by", "time", "artifacts", "accepted_open") if k in li}}
    save(st)
    audit(a.slug, "loopback", **rec)
    mx = CFG["max_loopbacks"]
    tag = " (không tính vào giới hạn)" if human else f" ({len(counted) + 1}/{mx})"
    with open(os.path.join(sdir(a.slug), "loopback.md"), "a", encoding="utf-8") as f:
        f.write(f"### Loop-back {len(st['loopbacks'])} — {rec['time'][:16]}\n- về: {a.stage} (từ {rec['from']})\n"
                f"- lý do: {a.reason}\n- bởi: {rec['by']}{tag}\n\n")
    print(f"Loop-back{tag}: {a.stage} → [R]. Later approved stages → re-verify: they reopen without new reviews if their files did not change.")


# ---------------------------------------------------------------- lead task, diary, learning

DIARY_HEADS = ["Diễn giải (chỗ hướng dẫn mơ hồ, mình chọn cách hiểu nào)", "Làm khác hướng dẫn (ở đâu, vì sao)",
               "Đánh đổi (phương án đã cân nhắc, vì sao chọn cái này)", "Câu hỏi còn mở"]


def diary_path(slug, stage):
    return os.path.join(sdir(slug), "memory", f"{stage}.md")


def cmd_task(a):
    st = load(a.slug)
    stage = a.stage or current(st)
    if not stage:
        sys.exit("all stages done")
    need_stage(st, stage)
    sc = CFG["stages"][stage]
    info = sinfo(st, stage)
    if info.get("status") == "todo":
        info["status"] = "in_progress"
        save(st)
        audit(a.slug, "stage_started", stage=stage)
    lead = sc.get("lead")
    print(f"{BOX[info['status']]} {sc['name']} ({stage}) — {sc['agents_md']}")
    print(f"  Người làm (lead): {CFG['roles'][lead]['name'] if lead else '—'}"
          + (f"; hỗ trợ: {', '.join(CFG['roles'][s]['name'] for s in sc['support'])}" if sc.get("support") else "")
          + f"; người duyệt: {', '.join(CFG['roles'][r]['name'] for r in reviewers(st, stage)) or '—'}")
    print(f"  Mục tiêu cổng: {sc['gate_note']}. Làm theo AGENTS.md {sc['agents_md']}; tự kiểm bằng {sc.get('lead') and CFG['roles'][lead]['file']}.")
    for step in steps_for(st, stage):
        print(f"  {step_box(st, stage, step)} {step['id']} {step['label']}" + (" (tùy chọn)" if step.get("optional") else ""))
    for r in reviewers(st, stage):
        rv = parse_review(review_path(a.slug, stage, r))
        if rv and rv["verdict"] in ("CHANGES", "BLOCK"):
            for lv, t in rv["findings"]:
                if lv in ("P1", "P2"):
                    print(f"  SỬA ({CFG['roles'][r]['name']}, vòng {rv['round']}): [{lv}] {t}")
    for rej in info.get("rejections", [])[-2:]:
        print(f"  SỬA (người dùng {rej['by']}): {rej['reason']}")
    if lead:
        for x in lessons_for(lead):
            print(f"  luật đã học: {x}")
    dp = diary_path(a.slug, stage)
    if not os.path.exists(dp):
        os.makedirs(os.path.dirname(dp), exist_ok=True)
        with open(dp, "w", encoding="utf-8") as f:
            f.write(f"# Nhật ký người làm — {sc['name']}\n\nMỗi dòng: `- <thời điểm> — <ghi chú>`. Người duyệt không đọc file này.\n\n"
                    + "".join(f"## {h}\n\n" for h in DIARY_HEADS))
    print(f"  Nhật ký (người duyệt không đọc): {os.path.relpath(dp, ROOT)}")
    print(f"  Xong thì: studio.py sense {a.slug} {stage} → review từng vai → gate")


def cmd_learn(a):
    st = load(a.slug)
    if a.stage not in stage_list(st):
        sys.exit(f"stage must be one of {', '.join(stage_list(st))}")
    if a.role not in list(CFG["roles"]) + ["all"]:
        sys.exit(f"--role: {', '.join(CFG['roles'])}, all")
    tier = "all" if a.all_channels else "channel"
    origin = f"{a.slug}/{a.stage}, {dt.date.today()}"
    add_lesson(tier, a.role, a.rule, origin)
    if a.forbid or a.require:
        rx = a.forbid or a.require
        try:
            re.compile(rx)
        except re.error as e:
            sys.exit(f"bad regex: {e}")
        if not a.file:
            sys.exit("--forbid/--require need --file (e.g. script.md)")
        p = LEARNED[tier]
        os.makedirs(os.path.dirname(p), exist_ok=True)
        data = json.load(open(p, encoding="utf-8")) if os.path.exists(p) else []
        sid = f"l{len(data) + 1}"
        data.append({"id": sid, "stage": a.stage, "file": a.file, ("forbid" if a.forbid else "require"): rx,
                     "first_words": a.first_words, "message": a.rule, "role": a.role,
                     "severity": "blocking" if a.blocking else "advisory", "origin": origin})
        with open(p, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
        print(f"  sensor learned:{sid} bound to {a.stage} ({'blocking' if a.blocking else 'advisory'}) in {os.path.relpath(p, ROOT) if tier == 'channel' else p}")
    audit(a.slug, "learning_kept", stage=a.stage, role=a.role, rule=a.rule, tier=tier, sensor=bool(a.forbid or a.require))
    print(f"kept for {'every channel' if tier == 'all' else 'this channel'}: [{a.role}] {a.rule}")


def add_lesson(tier, role, text, origin):
    p = LESSONS[tier]
    os.makedirs(os.path.dirname(p), exist_ok=True)
    new = not os.path.exists(p)
    with open(p, "a", encoding="utf-8") as f:
        if new:
            f.write("# lessons.md — luật rút ra từ các video đã làm\n\nMỗi vai đọc các dòng của mình khi làm và khi duyệt "
                    "(studio.py chèn sẵn). Một dòng một luật, có nguồn gốc.\n\n")
        f.write(f"- [{role}] {text} (từ {origin})\n")


def cmd_lesson(a):
    if a.action == "add":
        if not a.text:
            sys.exit('lesson add "rule" --role <role>')
        add_lesson("all" if a.all_channels else "channel", a.role, a.text, str(dt.date.today()))
        print("added")
        return
    for tier, p in LESSONS.items():
        if os.path.exists(p):
            for line in open(p, encoding="utf-8"):
                if line.startswith("- [") and (not a.role or f"[{a.role}]" in line or "[all]" in line):
                    print(("" if tier == "channel" else "(mọi kênh) ") + line.rstrip())
    for x in load_learned():
        if not a.role or x.get("role") == a.role:
            print(f"  sensor learned:{x['id']} [{x['stage']}] {x['message']} ({x['severity']}, {x['tier']})")


# ---------------------------------------------------------------- status file

def steps_for(st, stage):
    out = []
    for s in CFG["stages"][stage].get("steps", []):
        if s.get("type") and st["type"] not in s["type"]:
            continue
        if s.get("factual") and not st.get("factual"):
            continue
        out.append(s)
    return out


def step_box(st, stage, step):
    if step.get("file"):
        if step["file"].startswith("../"):
            ok = os.path.exists(os.path.normpath(os.path.join(wdir(st["slug"]), step["file"])))
        else:
            ok = bool(matches(st["slug"], step["file"]))
        if ok:
            return "[x]"
        return "[S]" if status(st, stage) in DONE else "[ ]"
    return "[x]" if status(st, stage) in DONE else ("[-]" if status(st, stage) != "todo" else "[ ]")


def write_status(st):
    sc = scope(st)
    L = [f"# {st['slug']}", "", "> Tự sinh bởi `studio.py` sau mỗi thay đổi. Đừng sửa tay: sửa bằng các lệnh của studio.", "",
         f"- Loại: {st['type']} · Phạm vi: {st['scope']} ({sc['name']}) · Dựa trên dữ kiện: {'có' if st.get('factual') else 'không'}",
         f"- Tiêu đề nháp: {st.get('title') or ''} · Chữ thumbnail: {st.get('thumb') or ''}" + (f" · Link: {st['url']}" if st.get("url") else ""),
         "- Ký hiệu: [ ] chưa làm · [-] đang làm · [?] chờ người duyệt · [R] bị trả lại, đang sửa · [x] xong · [S] bỏ qua", ""]
    for stage in stage_list(st):
        info = st["stages"].get(stage, {"status": "todo"})
        sc_ = CFG["stages"][stage]
        tail = ""
        if info.get("status") == "approved":
            tail = f" — duyệt: {info.get('by')} {info.get('time', '')[:10]}"
        elif info.get("status") == "skipped":
            tail = f" — bỏ qua: {info.get('reason')} ({info.get('by')})"
        elif info.get("status") == "escalated":
            tail = " — còn phát hiện sau vòng duyệt cuối, chờ người quyết"
        elif info.get("status") == "reverify":
            tail = " — kiểm lại sau loop-back"
        L.append(f"## {BOX.get(info.get('status', 'todo'), '[ ]')} {sc_['name']} ({sc_['agents_md']}) · cổng {gate_kind(st, stage)}{tail}")
        for step in steps_for(st, stage):
            L.append(f"- {step_box(st, stage, step)} {step['id']} {step['label']}" + (" (tùy chọn)" if step.get("optional") else ""))
        revs = []
        for r in reviewers(st, stage):
            rv = parse_review(review_path(st["slug"], stage, r))
            revs.append(f"{CFG['roles'][r]['name']}: {rv['verdict'] + ' v' + str(rv['round']) if rv and rv['verdict'] else '—'}")
        if revs:
            L.append("- duyệt: " + " · ".join(revs))
        for rej in info.get("rejections", []):
            L.append(f"- [R] {rej['by']} trả lại {rej['time'][:10]}: {rej['reason']}")
        L.append("")
    counted = sum(1 for x in st.get("loopbacks", []) if x.get("counted"))
    if st.get("loopbacks"):
        L.append(f"Loop-back: {len(st['loopbacks'])} lần ({counted}/{CFG['max_loopbacks']} do agent khởi động) — xem studio/loopback.md")
    with open(os.path.join(wdir(st["slug"]), "STATUS.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")


# ---------------------------------------------------------------- init / set / next / board / log / check-file

def cmd_init(a):
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", a.slug):
        sys.exit("slug: lower-case, no accents, words joined by - (e.g. vi-sao-bach-dang)")
    os.makedirs(sdir(a.slug), exist_ok=True)
    p = os.path.join(sdir(a.slug), "state.json")
    if os.path.exists(p) and not a.force:
        sys.exit(f"{p} exists: this video is already in the studio (studio.py next {a.slug})")
    sc = "tai-lieu" if a.strict else (a.scope or CFG["default_scope"][a.type])
    st = {"slug": a.slug, "type": a.type, "scope": sc, "factual": a.factual, "title": a.title or "", "thumb": a.thumb or "",
          "created": now(), "stages": {}, "loopbacks": []}
    save(st)
    audit(a.slug, "init", type=a.type, scope=sc, factual=a.factual, title=a.title)
    s = CFG["scopes"][sc]
    print(f"Studio for work/{a.slug}: type {a.type}, scope {sc} ({s['name']}: {s['note']})")
    print(f"  stages {' → '.join(stage_list(st))}; human gates: {', '.join(g for g in stage_list(st) if gate_kind(st, g) in ('human', 'publish'))}")
    cmd_next(argparse.Namespace(slug=a.slug))


def cmd_set(a):
    st = load(a.slug)
    for kv in a.pairs:
        k, _, v = kv.partition("=")
        if k not in ("title", "thumb", "factual", "scope", "url"):
            sys.exit(f"cannot set {k}")
        if k == "scope":
            if v not in CFG["scopes"]:
                sys.exit(f"scope: {', '.join(CFG['scopes'])}")
            if any(status(st, s) == "approved" for s in stage_list(st)) and not a.force:
                sys.exit("stages are already approved under the old scope; --force to change anyway (audited)")
        st[k] = (v.lower() in ("1", "true", "yes", "có")) if k == "factual" else v
        audit(a.slug, "set", key=k, value=st[k])
    save(st)
    print("ok")


def cmd_next(a):
    st = load(a.slug)
    stage = current(st)
    if not stage:
        print("All stages done. Pha 6: đo ngày 3/7/28; studio.py learn để giữ bài học.")
        return
    sc = CFG["stages"][stage]
    have, missing = artifacts(st, stage)
    info = sinfo(st, stage)
    print(f"{BOX[info.get('status', 'todo')]} {sc['name']} ({stage}) — {sc['agents_md']} — cổng {gate_kind(st, stage)}, "
          f"duyệt {review_class(st, stage)}" + (f" (tối đa {scope(st)['max_rounds']} vòng)" if review_class(st, stage) == "adversarial" else " (1 lượt)" if review_class(st, stage) == "advisory" else "")
          + f", phạm vi {st['scope']}")
    print("  files: " + (", ".join(have) or "none yet") + (f"; MISSING: {', '.join(missing)}" if missing else ""))
    print(f"  1. studio.py task {a.slug}          (người làm: {CFG['roles'][sc['lead']]['name'] if sc.get('lead') else '—'})")
    print(f"  2. studio.py sense {a.slug}")
    for r in reviewers(st, stage):
        rv = parse_review(review_path(a.slug, stage, r))
        state = "missing" if rv is None else (rv["verdict"] or "open") + f" r{rv['round']}" + (" stale" if rv and rv["artifacts"] != have else "")
        print(f"  3. studio.py review {a.slug} {stage} {r:<10} [{state}]")
    print(f"  4. studio.py gate {a.slug}")
    if stage in scope(st)["optional"]:
        print(f"  (tùy chọn trong phạm vi {st['scope']}: một người có thể bỏ qua — studio.py skip {a.slug} {stage} --by ... --reason ...)")


def cmd_board(a):
    st = load(a.slug)
    write_status(st)
    roles = list(CFG["roles"])
    print(f"{a.slug} (loại {st['type']}, {st['scope']})".ljust(31) + "".join(r[:9].ljust(10) for r in roles) + "trạng thái")
    for s in stage_list(st):
        sc = CFG["stages"][s]
        have, _ = artifacts(st, s)
        rs = reviewers(st, s)
        cells = []
        for r in roles:
            if r == sc.get("lead"):
                cells.append("LEAD".ljust(10))
                continue
            if r not in rs:
                cells.append("·".ljust(10))
                continue
            rv = parse_review(review_path(a.slug, s, r))
            v = "-" if rv is None else ((rv["verdict"] or "open")[:4] + f"{rv['round']}")
            if rv and rv["verdict"] and rv["artifacts"] != have and status(st, s) != "approved":
                v += "*"
            cells.append(v.ljust(10))
        info = st["stages"].get(s, {})
        print(f"  {BOX.get(info.get('status', 'todo'))} {sc['name'][:24]:<25}" + "".join(cells) + info.get("status", "todo")
              + (f" ({info['by']})" if info.get("by") else ""))
    print("  LEAD = người làm (không tự duyệt) · PASS2 = PASS ở vòng 2 · * = phiếu cũ (file đổi sau khi duyệt)")


def cmd_log(a):
    p = os.path.join(sdir(a.slug), "audit.jsonl")
    if not os.path.exists(p):
        sys.exit("no audit yet")
    rows = [json.loads(l) for l in open(p, encoding="utf-8")]
    if a.event:
        rows = [r for r in rows if r["event"] == a.event]
    for r in rows[-a.tail:]:
        extra = {k: v for k, v in r.items() if k not in ("time", "event")}
        print(f"  {r['time'][:19]}  {r['event']:<22} " + ", ".join(f"{k}={v}" for k, v in extra.items())[:150])


def cmd_check_file(a):
    path = os.path.abspath(a.path)
    m = re.search(r"/work/([a-z0-9-]+)/(.+)$", path)
    if not m:
        sys.exit("path must be inside work/<slug>/")
    slug, rel = m.group(1), m.group(2)
    st = load(slug)
    ran = 0
    for stage in stage_list(st):
        for sen in sensors_of(stage):
            if "write" in sen.get("fire_on", ["gate"]) and rel in sen.get("needs", []):
                r = run_one(sen, st, "write")
                ran += 1
                out = (r.get("output") or r.get("reason") or "").splitlines()
                print(f"  {stage}/{r['id']:<12} {r['status']:<8} {out[-1][:110] if out else ''}")
    if not ran:
        print(f"  no on-save checks for {rel}")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("init"); s.add_argument("slug"); s.add_argument("--type", choices=list(CFG["types"]), required=True)
    s.add_argument("--scope", choices=list(CFG["scopes"])); s.add_argument("--strict", action="store_true", help="= --scope tai-lieu")
    s.add_argument("--factual", action="store_true"); s.add_argument("--title"); s.add_argument("--thumb")
    s.add_argument("--force", action="store_true"); s.set_defaults(fn=cmd_init)
    s = sub.add_parser("next"); s.add_argument("slug"); s.set_defaults(fn=cmd_next)
    s = sub.add_parser("task"); s.add_argument("slug"); s.add_argument("stage", nargs="?"); s.set_defaults(fn=cmd_task)
    s = sub.add_parser("set"); s.add_argument("slug"); s.add_argument("pairs", nargs="+"); s.add_argument("--force", action="store_true")
    s.set_defaults(fn=cmd_set)
    s = sub.add_parser("sense"); s.add_argument("slug"); s.add_argument("stage", nargs="?")
    s.set_defaults(fn=lambda a: (lambda st: (need_stage(st, a.stage or current(st)), print_evidence(run_sensors(st, a.stage or current(st)))))(load(a.slug)))
    s = sub.add_parser("check-file"); s.add_argument("path"); s.set_defaults(fn=cmd_check_file)
    s = sub.add_parser("review"); s.add_argument("slug"); s.add_argument("stage"); s.add_argument("role", choices=list(CFG["roles"]))
    s.add_argument("--force", action="store_true"); s.set_defaults(fn=cmd_review)
    s = sub.add_parser("gate"); s.add_argument("slug"); s.add_argument("stage", nargs="?"); s.set_defaults(fn=cmd_gate)
    s = sub.add_parser("approve"); s.add_argument("slug"); s.add_argument("stage"); s.add_argument("--by", required=True)
    s.add_argument("--note"); s.add_argument("--word"); s.add_argument("--override", action="store_true")
    s.add_argument("--accept-open", action="store_true"); s.set_defaults(fn=cmd_approve)
    s = sub.add_parser("reject"); s.add_argument("slug"); s.add_argument("stage"); s.add_argument("--by", required=True)
    s.add_argument("--reason", required=True); s.set_defaults(fn=cmd_reject)
    s = sub.add_parser("skip"); s.add_argument("slug"); s.add_argument("stage"); s.add_argument("--by", required=True)
    s.add_argument("--reason", required=True); s.set_defaults(fn=cmd_skip)
    s = sub.add_parser("loopback"); s.add_argument("slug"); s.add_argument("stage"); s.add_argument("--reason", required=True)
    s.add_argument("--by"); s.set_defaults(fn=cmd_loopback)
    s = sub.add_parser("reopen", help="= loopback"); s.add_argument("slug"); s.add_argument("stage"); s.add_argument("--reason", default="reopen")
    s.add_argument("--by"); s.set_defaults(fn=cmd_loopback)
    s = sub.add_parser("learn"); s.add_argument("slug"); s.add_argument("stage"); s.add_argument("--role", required=True)
    s.add_argument("--rule", required=True); s.add_argument("--all-channels", action="store_true")
    g = s.add_mutually_exclusive_group(); g.add_argument("--forbid"); g.add_argument("--require")
    s.add_argument("--file"); s.add_argument("--first-words", type=int); s.add_argument("--blocking", action="store_true")
    s.set_defaults(fn=cmd_learn)
    s = sub.add_parser("lesson"); s.add_argument("action", choices=["add", "list"]); s.add_argument("text", nargs="?")
    s.add_argument("--role", default=None); s.add_argument("--all-channels", action="store_true"); s.add_argument("--from", dest="frm")
    s.set_defaults(fn=cmd_lesson)
    s = sub.add_parser("board"); s.add_argument("slug"); s.set_defaults(fn=cmd_board)
    s = sub.add_parser("log"); s.add_argument("slug"); s.add_argument("--event"); s.add_argument("--tail", type=int, default=40)
    s.set_defaults(fn=cmd_log)
    a = p.parse_args()
    if a.cmd == "lesson" and a.action == "add" and not a.role:
        a.role = "all"
    a.fn(a)


if __name__ == "__main__":
    main()
