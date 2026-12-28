#!/usr/bin/env python3
"""studio.py - a video lifecycle with role reviews and gates (modelled on AI-DLC): each stage
produces artifacts, automatic sensors measure them, each role (director, scriptwriter, voice,
visual, copyright, copy editor) writes a review bound to the exact files it saw, and a gate opens
only when every required role passes. Everything is recorded in an audit trail.

    python3 studio.py init <slug> --type A --factual --title "..." --thumb "CHỮ THUMB"
    python3 studio.py next <slug>                  # where am I, what is missing, what to run
    python3 studio.py sense <slug> [stage]          # run the sensors -> studio/evidence/<stage>.json
    python3 studio.py review <slug> <stage> <role>  # review sheet with evidence -> studio/reviews/
    python3 studio.py gate <slug> [stage]           # can this stage close? (auto gates close here)
    python3 studio.py approve <slug> <stage> --by "Tên" [--note ...] [--word đăng]
    python3 studio.py set <slug> title="..." thumb="..."
    python3 studio.py board <slug>                  # all stages x roles at a glance
    python3 studio.py log <slug>                    # audit trail
    python3 studio.py lesson add "luật" --role cau-chu --from <slug>
    python3 studio.py lesson list [--role X]

Folder: work/<slug>/studio/{state.json, audit.jsonl, evidence/, reviews/, sheets/}.
A review records a fingerprint of every artifact it judged; if a file changes afterwards the review
is STALE and the gate stays shut until that role reviews again. Verdicts: PASS, CHANGES, BLOCK.
"""
import argparse, datetime as dt, glob, hashlib, json, os, re, shlex, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SKILLS = os.path.dirname(HERE)
ROOT = os.path.dirname(os.path.dirname(SKILLS))
CFG = json.load(open(os.path.join(HERE, "stages.json"), encoding="utf-8"))
LESSONS = os.path.join(ROOT, "lessons.md")
VERDICTS = ("PASS", "CHANGES", "BLOCK")


def now():
    return dt.datetime.now().astimezone().isoformat(timespec="seconds")


def wdir(slug):
    return os.path.join(ROOT, "work", slug)


def sdir(slug):
    return os.path.join(wdir(slug), "studio")


def load(slug):
    p = os.path.join(sdir(slug), "state.json")
    if not os.path.exists(p):
        sys.exit(f"work/{slug} has no studio state. Run: studio.py init {slug} --type A|Q|S")
    return json.load(open(p, encoding="utf-8"))


def save(st):
    p = os.path.join(sdir(st["slug"]), "state.json")
    with open(p, "w", encoding="utf-8") as f:
        json.dump(st, f, ensure_ascii=False, indent=1)


def audit(slug, event, **kw):
    rec = {"time": now(), "event": event, **kw}
    with open(os.path.join(sdir(slug), "audit.jsonl"), "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def stage_list(st):
    return CFG["types"][st["type"]]


def current(st):
    for s in stage_list(st):
        if st["stages"].get(s, {}).get("status") != "approved":
            return s
    return None


def need_stage(st, stage):
    if stage not in stage_list(st):
        sys.exit(f"stage must be one of: {', '.join(stage_list(st))}")
    cur = current(st)
    order = stage_list(st)
    if cur and order.index(stage) > order.index(cur):
        sys.exit(f"{stage} comes after {cur}, which is not approved yet. Stages run in order.")


# ---------------------------------------------------------------- artifacts and fingerprints

def artifact_specs(st, stage):
    a = CFG["stages"][stage]["artifacts"]
    req = list(a.get("all", [])) + list(a.get(st["type"], []))
    if st.get("factual"):
        req += a.get("factual", [])
    return req, list(a.get("optional", []))


def resolve(slug, spec):
    """'a|b' -> the first that exists (or None)."""
    for name in spec.split("|"):
        if os.path.exists(os.path.join(wdir(slug), name)):
            return name
    return None


def fingerprint(path):
    full = path if os.path.isabs(path) else path
    if not os.path.exists(full):
        return None
    s = os.stat(full)
    if s.st_size < 8 * 1024 * 1024:
        with open(full, "rb") as f:
            return "sha1:" + hashlib.sha1(f.read()).hexdigest()[:16]
    return f"size:{s.st_size}:mtime:{s.st_mtime_ns}"   # big media: fast fingerprint


def artifacts(st, stage):
    req, opt = artifact_specs(st, stage)
    have, missing = {}, []
    for spec in req + opt:
        name = resolve(st["slug"], spec)
        if name:
            have[name] = fingerprint(os.path.join(wdir(st["slug"]), name))
        elif spec in req:
            missing.append(spec)
    # meta.json may point at a thumbnail: it is an artifact of packaging too
    meta = read_meta(st["slug"])
    if stage in ("dong-goi", "phat-hanh") and meta.get("thumbnail"):
        tp = meta_path(st["slug"], meta["thumbnail"])
        if os.path.exists(tp):
            have[os.path.relpath(tp, wdir(st["slug"]))] = fingerprint(tp)
        else:
            missing.append(meta["thumbnail"])
    return have, missing


def read_meta(slug):
    p = os.path.join(wdir(slug), "meta.json")
    try:
        return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {}
    except ValueError:
        return {}


def meta_path(slug, p):
    return p if os.path.isabs(p) else os.path.join(wdir(slug), p)


# ---------------------------------------------------------------- sensors

def fill(cmd, st):
    slug = st["slug"]
    meta = read_meta(slug)
    srt = next((os.path.join(wdir(slug), n) for n in ("joined.vi.srt", "voice.clean.vi.srt") if os.path.exists(os.path.join(wdir(slug), n))), "")
    vals = {"S": shlex.quote(SKILLS), "W": shlex.quote(wdir(slug)), "title": shlex.quote(st.get("title", "")),
            "thumb": shlex.quote(st.get("thumb", "") or " "), "srt": shlex.quote(srt),
            "meta_title": shlex.quote(meta.get("title", st.get("title", ""))),
            "thumbnail": shlex.quote(meta_path(slug, meta["thumbnail"]) if meta.get("thumbnail") else "")}
    return re.sub(r"\{(\w+)\}", lambda m: vals[m.group(1)], cmd)


def sensor_applies(sen, st):
    slug, w = st["slug"], wdir(st["slug"])
    if sen.get("type") and sen["type"] != st["type"]:
        return "not for this video type"
    for n in sen.get("needs", []):
        if not os.path.exists(os.path.join(w, n)):
            return f"missing {n}"
    if sen.get("needs_any") and not any(os.path.exists(os.path.join(w, n)) for n in sen["needs_any"]):
        return "missing " + " / ".join(sen["needs_any"])
    for k in sen.get("needs_state", []):
        if not st.get(k):
            return f"state has no {k} (studio.py set {slug} {k}=...)"
    meta = read_meta(slug)
    for k in sen.get("needs_meta", []):
        if not meta.get(k):
            return f"meta.json has no {k}"
    return None


def internal(kind, st):
    slug, w = st["slug"], wdir(st["slug"])
    if kind == "prompts":
        p = resolve(slug, "prompts.jsonl|prompts.txt")
        if not p:
            return 1, "no prompts.txt / prompts.jsonl"
        text = open(os.path.join(w, p), encoding="utf-8").read()
        blocks = [b for b in re.split(r"\n\s*\n", text) if b.strip()] if p.endswith(".txt") else text.splitlines()
        styles = sorted(set(re.findall(r'"style":\s*"([^"]+)"', text)))
        maps = [i + 1 for i, b in enumerate(blocks) if re.search(r"\b(map|bản đồ|chart|biểu đồ|graph|infographic|diagram with numbers)\b", b, re.I)]
        text_req = [i + 1 for i, b in enumerate(blocks) if re.search(r"\b(text reading|caption saying|with the words|chữ ghi)\b", b, re.I)]
        lines = [f"{len(blocks)} prompts in {p}" + (f", styles: {', '.join(styles)}" if styles else "")]
        code = 0
        if maps:
            lines.append(f"prompts {maps[:10]} ask the image model for a map/chart: maps and charts must come from geo.py/chart.py")
            code = 1
        if text_req:
            lines.append(f"prompts {text_req[:10]} ask for lettering in the image: AI renders text wrongly; add it in the edit")
        return code, "\n".join(lines)
    if kind == "images":
        imgs = sorted(f for f in glob.glob(os.path.join(w, "images", "*")) if f.lower().endswith((".png", ".jpg", ".jpeg", ".webp", ".mp4", ".mov")))
        if not imgs:
            return 0, "no images/ yet (sample images are reviewed at Dừng 1)"
        sheet = image_sheet(slug, imgs[:12])
        return 0, f"{len(imgs)} files in images/; sheet: {sheet}" if sheet else f"{len(imgs)} files in images/"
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
    """One frame from the middle of every timeline scene (so no scene is missed), else 12 evenly
    spaced frames; tiled 4 wide with the timestamp under each frame."""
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
    try:
        from PIL import Image, ImageDraw
    except ImportError:
        Image = None
    cols = 4
    rows = -(-len(frames) // cols)
    if Image:
        sheet = Image.new("RGB", (cols * 486, rows * 296), "black")
        d = ImageDraw.Draw(sheet)
        for i, (f, t) in enumerate(frames):
            x, y = (i % cols) * 486, (i // cols) * 296
            sheet.paste(Image.open(f), (x, y))
            d.text((x + 6, y + 274), f"{int(t // 60)}:{int(t % 60):02d}  #{i + 1}", fill=(230, 230, 230))
        sheet.save(out, quality=85)
    else:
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
    still = [f for f in files if not f.lower().endswith((".mp4", ".mov"))]
    if not still:
        return None
    args = []
    for f in still:
        args += ["-i", f]
    n = len(still)
    graph = "".join(f"[{i}:v]scale=480:270:force_original_aspect_ratio=decrease,pad=480:270:(ow-iw)/2:(oh-ih)/2[v{i}];" for i in range(n))
    cols = min(4, n)
    rows = -(-n // cols)
    layout = "|".join(f"{(i % cols) * 480}_{(i // cols) * 270}" for i in range(n))
    graph += "".join(f"[v{i}]" for i in range(n)) + (f"xstack=inputs={n}:layout={layout}:fill=black" if n > 1 else "null")
    r = subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y"] + args +
                       ["-filter_complex", graph, "-frames:v", "1", out], capture_output=True, text=True)
    return os.path.relpath(out, wdir(slug)) if r.returncode == 0 else None


def run_sensors(st, stage):
    res = []
    for sen in CFG["stages"][stage]["sensors"]:
        hard = sen.get("hard") or (sen.get("hard_if") == "factual" and st.get("factual"))
        skip = sensor_applies(sen, st)
        rec = {"id": sen["id"], "roles": sen["roles"], "hard": bool(hard), "time": now()}
        if skip:
            rec.update(status="skipped", reason=skip)
            # a hard sensor that cannot run because its input is missing is a failure, not a pass
            if hard and skip.startswith("missing") and sen.get("type") in (None, st["type"]) and not sen.get("optional"):
                rec["status"] = "fail"
            res.append(rec)
            continue
        if sen.get("internal"):
            code, out = internal(sen["internal"], st)
            cmd = f"(internal) {sen['internal']}"
        else:
            cmd = fill(sen["cmd"], st)
            p = subprocess.run(cmd, shell=True, capture_output=True, text=True, cwd=wdir(st["slug"]), timeout=1800)
            code, out = p.returncode, (p.stdout + ("\n" + p.stderr if p.stderr.strip() else ""))
        lines = [l for l in out.strip().splitlines() if l.strip()]
        rec.update(status="pass" if code == 0 else "fail", exit=code, cmd=cmd,
                   output="\n".join(lines[:60]) + (f"\n... ({len(lines) - 60} more lines)" if len(lines) > 60 else ""))
        res.append(rec)
    have, missing = artifacts(st, stage)
    ev = {"stage": stage, "time": now(), "artifacts": have, "missing": missing, "sensors": res}
    os.makedirs(os.path.join(sdir(st["slug"]), "evidence"), exist_ok=True)
    with open(os.path.join(sdir(st["slug"]), "evidence", f"{stage}.json"), "w", encoding="utf-8") as f:
        json.dump(ev, f, ensure_ascii=False, indent=1)
    return ev


def load_evidence(slug, stage):
    p = os.path.join(sdir(slug), "evidence", f"{stage}.json")
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else None


# ---------------------------------------------------------------- reviews

def review_path(slug, stage, role):
    return os.path.join(sdir(slug), "reviews", f"{stage}.{role}.md")


def parse_review(path):
    if not os.path.exists(path):
        return None
    text = open(path, encoding="utf-8").read()
    m = re.search(r"^VERDICT:\s*(PASS|CHANGES|BLOCK)\b", text, re.M)
    fp = {}
    blk = re.search(r"<!-- artifacts\n(.*?)\n-->", text, re.S)
    if blk:
        for line in blk.group(1).splitlines():
            k, _, v = line.partition(" = ")
            if k.strip():
                fp[k.strip()] = v.strip()
    findings = re.findall(r"^- \[(P[123])\]\s*(.+)$", text, re.M)
    return {"verdict": m.group(1) if m else None, "artifacts": fp, "findings": findings, "text": text}


def lessons_for(role):
    if not os.path.exists(LESSONS):
        return []
    out = []
    for line in open(LESSONS, encoding="utf-8"):
        m = re.match(r"^- \[(\w[\w-]*)\]\s*(.+)$", line.strip())
        if m and m.group(1) in (role, "all"):
            out.append(m.group(2))
    return out


def cmd_review(a):
    st = load(a.slug)
    need_stage(st, a.stage)
    if a.role not in CFG["stages"][a.stage]["roles"]:
        sys.exit(f"{a.role} does not review {a.stage}. Roles: {', '.join(CFG['stages'][a.stage]['roles']) or '(none)'}")
    ev = load_evidence(a.slug, a.stage)
    have, missing = artifacts(st, a.stage)
    if ev is None or ev["artifacts"] != have:
        ev = run_sensors(st, a.stage)
        print("  (evidence was missing or older than the files: sensors re-run)")
    p = review_path(a.slug, a.stage, a.role)
    if os.path.exists(p) and not a.force:
        old = parse_review(p)
        if old and old["artifacts"] == have and old["verdict"]:
            sys.exit(f"{p} is current ({old['verdict']}). Use --force to start a new review.")
    os.makedirs(os.path.dirname(p), exist_ok=True)
    role = CFG["roles"][a.role]
    mine = [s for s in ev["sensors"] if a.role in s["roles"]]
    L = [f"# Duyệt: {CFG['stages'][a.stage]['name']} — {role['name']}", "",
         f"Video: `{a.slug}` · loại {st['type']} · {'dựa trên dữ kiện' if st.get('factual') else 'không dựa trên dữ kiện'} · "
         f"tiêu đề nháp: {st.get('title') or '(chưa có)'}", "",
         f"Đọc trước: `.agents/skills/yt-studio/{role['file']}` (danh mục kiểm của vai này). "
         "Xem file thật, không chỉ đọc số đo. Chỉ ghi điều thấy được; không suy đoán.", "",
         "## File được duyệt", ""]
    L += [f"- `{k}`" for k in have] or ["- (không có)"]
    if missing:
        L += ["", "Thiếu: " + ", ".join(missing)]
    L += ["", "## Bằng chứng tự động (cảm biến)", ""]
    for s in mine:
        L.append(f"### {s['id']}: {s['status'].upper()}" + (" (cứng)" if s["hard"] else "") + (f" — {s.get('reason')}" if s.get("reason") else ""))
        if s.get("output"):
            L += ["```", s["output"][:3000], "```"]
    if not mine:
        L.append("(vai này không có cảm biến ở bước này: duyệt bằng cách xem file)")
    les = lessons_for(a.role)
    if les:
        L += ["", "## Luật đã rút ra từ các video trước (lessons.md)", ""] + [f"- {x}" for x in les]
    L += ["", "## Nhận xét", "",
          "Mỗi dòng một phát hiện: mức độ, vị trí (file:dòng hoặc mm:ss), vấn đề, cách sửa.",
          "P1 = phải sửa trước khi qua bước; P2 = nên sửa; P3 = gợi ý.", "",
          "- [P2] (ví dụ) script.md:12 câu dài 48 từ, giọng đọc hụt hơi → tách làm hai", "",
          "## Kết luận", "",
          "Một trong: PASS (qua), CHANGES (sửa rồi duyệt lại), BLOCK (không được làm tiếp).",
          "PASS không được có phát hiện P1.", "", "VERDICT: ", "",
          "<!-- artifacts"] + [f"{k} = {v}" for k, v in have.items()] + ["-->"]
    with open(p, "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")
    audit(a.slug, "review_opened", stage=a.stage, role=a.role)
    print(f"Wrote {os.path.relpath(p, ROOT)}. Fill 'Nhận xét' and the VERDICT line, then: studio.py gate {a.slug} {a.stage}")


# ---------------------------------------------------------------- gate

def evaluate(st, stage, rerun=False):
    have, missing = artifacts(st, stage)
    ev = load_evidence(st["slug"], stage)
    if rerun or ev is None or ev["artifacts"] != have:
        ev = run_sensors(st, stage)
    problems, roles = [], {}
    # anything an earlier, approved stage signed off must still be the same file
    for prev in stage_list(st)[:stage_list(st).index(stage)]:
        info = st["stages"].get(prev, {})
        if info.get("status") != "approved":
            continue
        for name, fp in (info.get("artifacts") or {}).items():
            cur = fingerprint(os.path.join(wdir(st["slug"]), name))
            if cur != fp:
                problems.append(f"{name} changed after '{CFG['stages'][prev]['name']}' was approved: "
                                f"studio.py reopen {st['slug']} {prev}, review again")
    if missing:
        problems.append("missing artifacts: " + ", ".join(missing))
    for s in ev["sensors"]:
        if s["hard"] and s["status"] == "fail":
            problems.append(f"hard sensor {s['id']} failed" + (f" ({s.get('reason')})" if s.get("reason") else ""))
    for r in CFG["stages"][stage]["roles"]:
        rv = parse_review(review_path(st["slug"], stage, r))
        if rv is None:
            roles[r] = "missing"
        elif not rv["verdict"]:
            roles[r] = "open"
        elif rv["artifacts"] != have:
            roles[r] = "stale"
        elif rv["verdict"] == "PASS" and any(lvl == "P1" for lvl, _ in rv["findings"]):
            roles[r] = "invalid (PASS with a P1)"
        else:
            roles[r] = rv["verdict"]
    for r, v in roles.items():
        if v != "PASS":
            problems.append(f"{CFG['roles'][r]['name']}: {v}")
    return problems, roles, ev


def cmd_gate(a):
    st = load(a.slug)
    stage = a.stage or current(st)
    if not stage:
        sys.exit("all stages approved")
    need_stage(st, stage)
    problems, roles, ev = evaluate(st, stage, rerun=True)   # a gate always measures the files as they are now
    sc = CFG["stages"][stage]
    print(f"{sc['name']} ({stage}) — {sc['agents_md']}")
    for s in ev["sensors"]:
        print(f"  sensor {s['id']:<12} {s['status']:<8}" + (" HARD" if s["hard"] else "") + (f"  {s.get('reason', '')}" if s["status"] == "skipped" else ""))
    for r, v in roles.items():
        print(f"  review {CFG['roles'][r]['name']:<22} {v}")
    if problems:
        st["stages"].setdefault(stage, {})["status"] = "blocked" if any("BLOCK" in p for p in problems) else "in_progress"
        save(st)
        print("GATE SHUT:\n  - " + "\n  - ".join(problems))
        audit(a.slug, "gate_shut", stage=stage, problems=problems)
        sys.exit(1)
    if sc["gate"] in ("auto", "none") and not st.get("strict"):
        approve(st, stage, "auto", "all roles PASS, hard sensors pass")
        print(f"GATE OPEN: {stage} approved automatically. Next: {current(st) or 'done'}")
        return
    st["stages"].setdefault(stage, {})["status"] = "awaiting_human"
    save(st)
    audit(a.slug, "gate_ready", stage=stage)
    word = ' --word "đăng"' if sc["gate"] == "publish" else ""
    print(f"READY FOR HUMAN: {sc['gate_note']}.\n  Show the user the artifacts and reviews, then on their explicit yes:\n"
          f"  studio.py approve {a.slug} {stage} --by \"<tên>\"{word}")


def approve(st, stage, by, note):
    have, _ = artifacts(st, stage)
    st["stages"][stage] = {"status": "approved", "by": by, "time": now(), "note": note, "artifacts": have}
    save(st)
    audit(st["slug"], "approved", stage=stage, by=by, note=note)


def cmd_reopen(a):
    st = load(a.slug)
    order = stage_list(st)
    if a.stage not in order:
        sys.exit(f"stage must be one of: {', '.join(order)}")
    for s_ in order[order.index(a.stage):]:
        if st["stages"].get(s_, {}).get("status") == "approved":
            st["stages"][s_] = {"status": "reopened", "time": now()}
    save(st)
    audit(a.slug, "reopened", stage=a.stage, reason=a.reason or "")
    print(f"{a.stage} and every later stage reopened. Reviews made before the change are stale and must be redone.")


def cmd_approve(a):
    st = load(a.slug)
    need_stage(st, a.stage)
    if CFG["stages"][a.stage]["gate"] == "publish" and (a.word or "").strip().lower() != "đăng":
        sys.exit('Publishing needs the user\'s explicit word: --word "đăng"')
    if a.by.lower() in ("auto", "agent", "ai") and CFG["stages"][a.stage]["gate"] in ("human", "publish"):
        sys.exit("This gate needs a person. --by is the name of the person who said yes.")
    problems, _, _ = evaluate(st, a.stage, rerun=True)
    if problems and not a.override:
        sys.exit("Cannot approve, the gate is shut:\n  - " + "\n  - ".join(problems))
    if problems and a.override:
        if not a.note:
            sys.exit("--override needs --note with the reason (it goes into the audit)")
        audit(a.slug, "override", stage=a.stage, by=a.by, problems=problems, note=a.note)
    if CFG["stages"][a.stage]["gate"] == "publish" and (a.word or "").strip().lower() != "đăng":
        sys.exit('Publishing needs the user\'s explicit word: --word "đăng"')
    if a.by.lower() in ("auto", "agent", "ai") and CFG["stages"][a.stage]["gate"] in ("human", "publish"):
        sys.exit("This gate needs a person. --by is the name of the person who said yes.")
    approve(st, a.stage, a.by, a.note or "")
    print(f"{a.stage} approved by {a.by}. Next: {current(st) or 'done'}")
    if CFG["stages"][a.stage]["gate"] == "publish":
        print("  Now (and only now): yt-upload/upload.py upload final.mp4 --meta meta.json --yes")


# ---------------------------------------------------------------- init / next / board / log / set / lessons

def cmd_init(a):
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", a.slug):
        sys.exit("slug: lower-case, no accents, words joined by - (e.g. vi-sao-bach-dang)")
    os.makedirs(sdir(a.slug), exist_ok=True)
    p = os.path.join(sdir(a.slug), "state.json")
    if os.path.exists(p) and not a.force:
        sys.exit(f"{p} exists: this video is already in the studio (studio.py next {a.slug})")
    st = {"slug": a.slug, "type": a.type, "factual": a.factual, "strict": a.strict, "title": a.title or "",
          "thumb": a.thumb or "", "created": now(), "stages": {}}
    save(st)
    audit(a.slug, "init", type=a.type, factual=a.factual, strict=a.strict, title=a.title)
    print(f"Studio for work/{a.slug}: type {a.type}, stages {' → '.join(stage_list(st))}" + (" (strict: every gate needs a person)" if a.strict else ""))
    cmd_next(argparse.Namespace(slug=a.slug))


def cmd_set(a):
    st = load(a.slug)
    for kv in a.pairs:
        k, _, v = kv.partition("=")
        if k not in ("title", "thumb", "factual", "strict"):
            sys.exit(f"cannot set {k}")
        st[k] = (v.lower() in ("1", "true", "yes", "có")) if k in ("factual", "strict") else v
        audit(a.slug, "set", key=k, value=st[k])
    save(st)
    print("ok")


def cmd_next(a):
    st = load(a.slug)
    stage = current(st)
    if not stage:
        print("All stages approved. Pha 6: đo ngày 3/7/28 và ghi lessons.")
        return
    sc = CFG["stages"][stage]
    have, missing = artifacts(st, stage)
    print(f"Stage: {sc['name']} ({stage}) — {sc['agents_md']} — gate: {sc['gate']} ({sc['gate_note']})")
    print("  artifacts: " + (", ".join(have) or "none yet") + (f"; MISSING: {', '.join(missing)}" if missing else ""))
    if missing:
        print("  1. produce the missing files following AGENTS.md for this phase")
    print(f"  2. studio.py sense {a.slug} {stage}")
    for r in sc["roles"]:
        rv = parse_review(review_path(a.slug, stage, r))
        state = "missing" if rv is None else (rv["verdict"] or "open") + (" (stale)" if rv and rv["artifacts"] != have else "")
        print(f"  3. studio.py review {a.slug} {stage} {r:<10} [{state}]")
    print(f"  4. studio.py gate {a.slug} {stage}")


def cmd_board(a):
    st = load(a.slug)
    roles = list(CFG["roles"])
    print(f"{a.slug} (loại {st['type']})".ljust(26) + "".join(r[:9].ljust(10) for r in roles) + "trạng thái")
    for s in stage_list(st):
        sc = CFG["stages"][s]
        have, _ = artifacts(st, s)
        cells = []
        for r in roles:
            if r not in sc["roles"]:
                cells.append("·".ljust(10))
                continue
            rv = parse_review(review_path(a.slug, s, r))
            v = "-" if rv is None else (rv["verdict"] or "open")
            if rv and rv["verdict"] and rv["artifacts"] != have and st["stages"].get(s, {}).get("status") != "approved":
                v += "*"
            cells.append(v.ljust(10))
        info = st["stages"].get(s, {})
        status = info.get("status", "todo") + (f" ({info['by']})" if info.get("by") else "")
        print(f"  {sc['name'][:22]:<24}" + "".join(cells) + status)
    print("  * = review stale (file changed after the review)")


def cmd_log(a):
    p = os.path.join(sdir(a.slug), "audit.jsonl")
    if not os.path.exists(p):
        sys.exit("no audit yet")
    for line in open(p, encoding="utf-8"):
        r = json.loads(line)
        extra = {k: v for k, v in r.items() if k not in ("time", "event")}
        print(f"  {r['time'][:19]}  {r['event']:<14} " + ", ".join(f"{k}={v}" for k, v in extra.items())[:160])


def cmd_lesson(a):
    if a.action == "list":
        if not os.path.exists(LESSONS):
            sys.exit("no lessons.md yet")
        for line in open(LESSONS, encoding="utf-8"):
            if line.startswith("- [") and (not a.role or f"[{a.role}]" in line or "[all]" in line):
                print(line.rstrip())
        return
    if not a.text:
        sys.exit('lesson add "rule" --role <role>')
    if a.role not in list(CFG["roles"]) + ["all"]:
        sys.exit(f"--role must be one of {', '.join(CFG['roles'])}, all")
    new = not os.path.exists(LESSONS)
    with open(LESSONS, "a", encoding="utf-8") as f:
        if new:
            f.write("# lessons.md — luật rút ra từ các video đã làm\n\n"
                    "Mỗi vai đọc các dòng của mình khi duyệt (studio.py review chèn sẵn). Một dòng một luật, có nguồn gốc.\n\n")
        f.write(f"- [{a.role}] {a.text}" + (f" (từ {a.frm}, {dt.date.today()})" if a.frm else f" ({dt.date.today()})") + "\n")
    if a.frm and os.path.exists(sdir(a.frm)):
        audit(a.frm, "lesson", role=a.role, text=a.text)
    print("added")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("init"); s.add_argument("slug"); s.add_argument("--type", choices=list(CFG["types"]), required=True)
    s.add_argument("--factual", action="store_true"); s.add_argument("--strict", action="store_true", help="every gate needs a person")
    s.add_argument("--title"); s.add_argument("--thumb"); s.add_argument("--force", action="store_true"); s.set_defaults(fn=cmd_init)
    s = sub.add_parser("next"); s.add_argument("slug"); s.set_defaults(fn=cmd_next)
    s = sub.add_parser("set"); s.add_argument("slug"); s.add_argument("pairs", nargs="+"); s.set_defaults(fn=cmd_set)
    s = sub.add_parser("sense"); s.add_argument("slug"); s.add_argument("stage", nargs="?")
    s.set_defaults(fn=lambda a: (lambda st: (need_stage(st, a.stage or current(st)),
                                              print_evidence(run_sensors(st, a.stage or current(st)))))(load(a.slug)))
    s = sub.add_parser("review"); s.add_argument("slug"); s.add_argument("stage"); s.add_argument("role", choices=list(CFG["roles"]))
    s.add_argument("--force", action="store_true"); s.set_defaults(fn=cmd_review)
    s = sub.add_parser("gate"); s.add_argument("slug"); s.add_argument("stage", nargs="?"); s.add_argument("--rerun", action="store_true")
    s.set_defaults(fn=cmd_gate)
    s = sub.add_parser("approve"); s.add_argument("slug"); s.add_argument("stage"); s.add_argument("--by", required=True)
    s.add_argument("--note"); s.add_argument("--word"); s.add_argument("--override", action="store_true"); s.set_defaults(fn=cmd_approve)
    s = sub.add_parser("reopen"); s.add_argument("slug"); s.add_argument("stage"); s.add_argument("--reason")
    s.set_defaults(fn=cmd_reopen)
    s = sub.add_parser("board"); s.add_argument("slug"); s.set_defaults(fn=cmd_board)
    s = sub.add_parser("log"); s.add_argument("slug"); s.set_defaults(fn=cmd_log)
    s = sub.add_parser("lesson"); s.add_argument("action", choices=["add", "list"]); s.add_argument("text", nargs="?")
    s.add_argument("--role", default="all"); s.add_argument("--from", dest="frm"); s.set_defaults(fn=cmd_lesson)
    a = p.parse_args()
    a.fn(a)


def print_evidence(ev):
    print(f"Evidence for {ev['stage']}: " + (", ".join(ev["artifacts"]) or "no artifacts") + (f"; missing {', '.join(ev['missing'])}" if ev["missing"] else ""))
    for s in ev["sensors"]:
        first = (s.get("output") or s.get("reason") or "").splitlines()
        print(f"  {s['id']:<12} {s['status']:<8}" + (" HARD" if s["hard"] else "     ") + f"  {first[-1][:110] if first else ''}")


if __name__ == "__main__":
    main()
