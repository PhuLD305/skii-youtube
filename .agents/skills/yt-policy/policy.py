#!/usr/bin/env python3
"""policy.py - pre-publish check of one video's work folder against YouTube's policies, the
monetization rules, and the Vietnamese rules this pack already knows about.

    python3 policy.py check work/bach-dang                 # meta.json, script, subtitles, assets, prompts
    python3 policy.py check work/bach-dang --strict        # WARN also fails (exit 1)
    python3 policy.py check --meta meta.json --script script.md --srt final.vi.srt --assets assets.md
    python3 policy.py words                                # the word lists it scans for

Findings:
  BLOCK  do not publish until fixed (missing disclosure, unlicensed music, medical claim, ...)
  WARN   decide consciously (limited ads likely, clickbait wording, missing licence detail, ...)
  INFO   reminders that depend on things a file cannot show
Exit code 1 when any BLOCK (or any WARN with --strict). The word scan is a filter, not a judge: it
finds lines worth a human look and misses anything said in other words.

Files found in a folder: meta.json, *.md with a script (not assets.md / sources.md), the longest
*.srt (the final transcript), assets.md, prompts.jsonl / prompts.txt (yt-style), *.claims.json.
"""
import argparse, glob, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SKILLS = os.path.dirname(HERE)

# word lists: (regex, label). Vietnamese with and without diacritics where people type both.
PROFANITY = r"\b(đm|dm|đmm|dmm|vcl|vkl|vl|vãi lồn|đéo|deo|địt|dit me|lồn|cặc|cac|buồi|đụ|đĩ|fuck|fucking|shit|bitch|motherfucker)\b"
MILD = r"\b(vãi|chết tiệt|mẹ kiếp|khốn nạn|damn|hell|crap)\b"
GRAPHIC = r"\b(máu me|máu chảy|xác chết|thi thể|chặt đầu|chém đầu|mổ bụng|phanh thây|tra tấn|hành quyết|thảm sát|tự sát|tự tử|treo cổ|gore|beheading|decapitat\w*|massacre|suicide|torture)\b"
DRUGS = r"\b(ma túy|ma tuý|cần sa|thuốc lắc|heroin|cocaine|ketamine|bóng cười|meth)\b"
SEXUAL = r"\b(khiêu dâm|làm tình|quan hệ tình dục|sex|porn\w*|nude|khỏa thân|khoả thân)\b"
WEAPONS = r"\b(chế tạo bom|làm bom|chế súng|thuốc nổ tự chế|bom xăng|how to make a bomb)\b"
MEDICAL = r"\b(chữa khỏi|chữa dứt điểm|trị dứt điểm|khỏi hẳn|thay thế thuốc|không cần (uống )?thuốc|không cần đi (khám|bác sĩ)|bỏ thuốc|chữa (được )?ung thư|diệt tế bào ung thư|vắc[- ]?xin gây|vaccine gây|thải độc|detox gan|cure[sd]? cancer|miracle cure)\b"
FINANCE = r"\b(chắc chắn (lãi|thắng|có lời|x\d)|cam kết lợi nhuận|lãi suất \d+ ?%/(ngày|tuần|tháng)|x\d+ tài khoản|làm giàu nhanh|kèo thơm|all[- ]in|không thể lỗ|lợi nhuận đảm bảo|guaranteed (profit|returns?)|get rich quick)\b"
INVEST = r"\b(nên mua|mua ngay|bán ngay|đầu tư ngay|múc|vào lệnh|mã [A-Z]{3}\b)"
CLICKBAIT = r"(\bSỐC\b|\bsốc\b|sự thật bị che giấu|không ai dám nói|bị cấm phát sóng|100% (thật|sự thật)|bạn sẽ không tin|cực kỳ nguy hiểm|khẩn cấp|\bBREAKING\b|you won't believe)"
SPONSOR = r"\b(tài trợ|nhà tài trợ|được tài trợ|sponsor\w*|mã giảm giá|link (mua|đăng ký|affiliate)|affiliate|hợp tác (cùng|với) (nhãn hàng|thương hiệu)|ưu đãi độc quyền|giảm \d+ ?% khi)\b"
SUPPLEMENT = r"\b(thực phẩm chức năng|thực phẩm bảo vệ sức khỏe|thực phẩm bảo vệ sức khoẻ|TPCN|viên uống)\b"
SUPP_DISCLAIMER = r"không phải là thuốc,? (và )?không có tác dụng thay thế thuốc chữa bệnh"
KIDS = r"\b(thiếu nhi|cho bé|các bé|bé yêu|mầm non|trẻ em|nursery|kids|for children)\b"
SEA_WRONG = r"\b(South China Sea|biển Nam Trung Hoa|Nam Hải|Nansha|Xisha|Tây Sa|Nam Sa|đường chín đoạn|đường lưỡi bò)\b"
SEA_TOPIC = r"\b(Biển Đông|Hoàng Sa|Trường Sa|East Sea|Paracel|Spratly)\b"
NC_LICENSE = r"\b(CC[- ]?BY[- ]?NC\w*|NC[- ]?SA|NonCommercial|phi thương mại|non-commercial|editorial use only|chỉ dùng biên tập)\b"
OK_LICENSE = r"\b(CC0|CC[- ]?BY(?![- ]?NC)[\w.-]*|public domain|phạm vi công cộng|PD-\w+|YouTube Audio Library|thư viện âm thanh YouTube|đã mua|licensed|giấy phép|license|bản quyền của (mình|kênh|tôi)|tự (quay|chụp|làm|vẽ)|own footage|geo\.py|chart\.py|AI \(|Google Flow|Imagen|Veo|Natural Earth|NASA)\b"
MUSIC = r"\b(nhạc|music|bgm|soundtrack|bài hát|song)\b"
PHOTOREAL_CATEGORIES = {"Điện ảnh & chân thực"}


def load_text(path):
    with open(path, encoding="utf-8", errors="replace") as f:
        return f.read()


def srt_lines(path):
    """(timestamp, text) per cue."""
    out = []
    for b in re.split(r"\n\s*\n", load_text(path).strip()):
        L = b.splitlines()
        k = next((i for i, l in enumerate(L) if "-->" in l), None)
        if k is None:
            continue
        m = re.match(r"(\d+):(\d+):(\d+)", L[k])
        sec = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + int(m.group(3)) if m else 0
        out.append((sec, " ".join(x.strip() for x in L[k + 1:])))
    return out


def find_files(folder):
    f = {}
    p = os.path.join(folder, "meta.json")
    f["meta"] = p if os.path.isfile(p) else None
    mds = [x for x in glob.glob(os.path.join(folder, "*.md"))
           if os.path.basename(x).lower() not in ("assets.md", "sources.md", "readme.md")]
    f["script"] = max(mds, key=os.path.getsize) if mds else None
    srts = glob.glob(os.path.join(folder, "*.srt"))
    vi = [s for s in srts if re.search(r"\.vi\.srt$", s)] or srts
    f["srt"] = max(vi, key=os.path.getsize) if vi else None
    p = os.path.join(folder, "assets.md")
    f["assets"] = p if os.path.isfile(p) else None
    pr = [x for x in (os.path.join(folder, "prompts.jsonl"), os.path.join(folder, "prompts.txt")) if os.path.isfile(x)]
    f["prompts"] = pr[0] if pr else None
    cl = glob.glob(os.path.join(folder, "*.claims.json"))
    f["claims"] = cl[0] if cl else None
    return f


class Report:
    def __init__(self):
        self.items = []

    def add(self, level, area, msg, where=""):
        self.items.append((level, area, msg, where))

    def show(self):
        order = {"BLOCK": 0, "WARN": 1, "INFO": 2}
        for lvl, area, msg, where in sorted(self.items, key=lambda x: order[x[0]]):
            print(f"  {lvl:<5} [{area}] {msg}" + (f"\n          {where}" if where else ""))
        b = sum(1 for i in self.items if i[0] == "BLOCK")
        w = sum(1 for i in self.items if i[0] == "WARN")
        return b, w


def scan(text_lines, rx, flags=re.I):
    """[(location, line)] for lines matching rx."""
    r = re.compile(rx, flags)
    return [(loc, line) for loc, line in text_lines if r.search(line)]


def loc_lines(path, kind):
    if kind == "srt":
        return [(f"{os.path.basename(path)} {t // 60}:{t % 60:02d}", txt) for t, txt in srt_lines(path)]
    return [(f"{os.path.basename(path)}:{n}", l.strip()) for n, l in enumerate(load_text(path).splitlines(), 1) if l.strip()]


def first(hits, n=2):
    return " | ".join(f"{loc}: {line[:90]}" for loc, line in hits[:n])


def style_categories(prompts_path):
    cats = set()
    try:
        lib = {s["key"]: s["category"] for s in json.load(open(os.path.join(SKILLS, "yt-style", "styles.json"), encoding="utf-8"))}
    except Exception:
        return cats, set()
    keys = set()
    if prompts_path.endswith(".jsonl"):
        for line in load_text(prompts_path).splitlines():
            try:
                keys.add(json.loads(line)["style"])
            except Exception:
                pass
    return {lib[k] for k in keys if k in lib}, keys


def cmd_check(a):
    files = find_files(a.folder) if a.folder else {}
    for k in ("meta", "script", "srt", "assets", "prompts", "claims"):
        v = getattr(a, k, None)
        if v:
            files[k] = v
    r = Report()
    print("Files: " + ", ".join(f"{k}={os.path.basename(v)}" for k, v in files.items() if v) or "none")

    meta = {}
    if files.get("meta"):
        try:
            meta = json.load(open(files["meta"], encoding="utf-8"))
        except json.JSONDecodeError as e:
            r.add("BLOCK", "meta", f"meta.json is not valid JSON: {e.msg} (line {e.lineno})")
    else:
        r.add("WARN", "meta", "no meta.json: title/description/disclosures not checked")

    title, desc = meta.get("title", ""), meta.get("description", "")
    meta_lines = [("title", title)] + [(f"description:{i}", l) for i, l in enumerate(desc.splitlines(), 1) if l.strip()]
    spoken = []
    if files.get("srt"):
        spoken += loc_lines(files["srt"], "srt")
    if files.get("script"):
        spoken += loc_lines(files["script"], "md")
    everything = meta_lines + spoken

    # --- metadata
    if meta:
        if len(title) > 100:
            r.add("BLOCK", "meta", f"title is {len(title)} characters (max 100)")
        caps = re.findall(r"\b[A-ZÀ-ỸĐ]{2,}\b", title)
        words = re.findall(r"\w+", title)
        if words and len(caps) / len(words) > 0.5:
            r.add("WARN", "meta", "title is mostly CAPITALS: reads as clickbait, and Studio may limit ads")
        tags = re.findall(r"#\w+", title + " " + desc)
        if len(tags) > 60:
            r.add("BLOCK", "meta", f"{len(tags)} hashtags: over 60 and YouTube ignores ALL of them")
        elif len(tags) > 15:
            r.add("WARN", "meta", f"{len(tags)} hashtags: only 3 show; many hashtags read as spam. Keep 3-5")
        if sum(len(t) for t in meta.get("tags", [])) > 450:
            r.add("WARN", "meta", "tags close to the 500-character limit; tags matter little, cut them")
        if "ai_content" not in meta:
            r.add("BLOCK", "AI", "meta.json has no ai_content (true/false). yt-upload refuses to upload without it")
        if "made_for_kids" not in meta:
            r.add("WARN", "kids", "made_for_kids not set explicitly. Decide it: it is a legal declaration (COPPA), "
                  "not a reach setting. Made-for-kids videos lose comments, notifications and personalised ads")
        if meta.get("privacy") == "public" and not meta.get("publish_at"):
            r.add("INFO", "meta", "uploads straight to public: no chance to check the processed video first")

    # --- clickbait / misleading
    cb = scan(meta_lines, CLICKBAIT)
    if cb:
        r.add("WARN", "misleading", "clickbait wording in title/description: only keep it if the video delivers it "
              "literally (misleading metadata is a spam-policy violation)", first(cb))

    # --- AI disclosure
    cats, keys = style_categories(files["prompts"]) if files.get("prompts") else (set(), set())
    photoreal = cats & PHOTOREAL_CATEGORIES
    if files.get("prompts") and meta and meta.get("ai_content") is False:
        if photoreal:
            r.add("BLOCK", "AI", f"prompts use a photoreal style ({', '.join(sorted(keys))}) but ai_content is false. "
                  "Realistic AI images of real people, events or places must be disclosed")
        else:
            r.add("WARN", "AI", "this video has AI-generated images and ai_content is false. Fine only if every AI "
                  "image is clearly non-realistic (animation, painting, diagram)")
    if photoreal:
        lab = scan(spoken + meta_lines, r"(ảnh|hình) minh họa AI|AI-generated|tạo bằng AI|minh họa bằng AI")
        if not lab:
            r.add("WARN", "AI", "photoreal AI images but no 'Ảnh minh họa AI' label found in script/description")

    # --- ads suitability
    first30 = [(l, t) for l, t in spoken if re.search(r" 0:[0-2]\d$", l)]
    p = scan(everything, PROFANITY)
    if p:
        in_meta = [h for h in p if h[0] in ("title",) or h[0].startswith("description")]
        early = [h for h in p if h in first30]
        lvl = "BLOCK" if in_meta else "WARN"
        r.add(lvl, "ads", f"strong profanity: {len(p)} line(s)" + (" in title/description" if in_meta else "")
              + (", some in the first 30 s" if early else "") + ". Strong swearing early or in metadata usually "
              "means limited or no ads", first(p))
    m = scan(everything, MILD)
    if len(m) >= 5:
        r.add("INFO", "ads", f"mild swearing in {len(m)} lines: fine for ads when occasional", first(m, 1))
    for rx, label, msg in ((GRAPHIC, "violence", "graphic violence / death words: needs educational/documentary "
                            "context in the video itself; keep it out of the thumbnail, title and first seconds"),
                           (DRUGS, "drugs", "drug references: fine as education/news; no instructions, no glamour"),
                           (SEXUAL, "sexual", "sexual content words: likely age restriction / limited ads"),
                           (WEAPONS, "dangerous", "instructions for weapons/explosives are removed outright")):
        h = scan(everything, rx)
        if h:
            in_meta = any(x[0] == "title" for x in h)
            lvl = "BLOCK" if label == "dangerous" else ("WARN" if in_meta or len(h) > 3 else "INFO")
            r.add(lvl, label, f"{msg} ({len(h)} line(s))", first(h))

    # --- medical, finance
    h = scan(everything, MEDICAL)
    if h:
        r.add("BLOCK", "medical", "medical claims that contradict health authorities are removed "
              "(medical misinformation policy). Rewrite with sources from WHO / Bộ Y tế, or cut", first(h))
    h = scan(everything, FINANCE)
    if h:
        r.add("BLOCK", "finance", "guaranteed-profit wording: YouTube treats it as a scam signal", first(h))
    h = scan(everything, INVEST, flags=0)
    if h:
        r.add("WARN", "finance", "buy/sell calls on specific assets: investment advice needs a licence in Vietnam "
              "(Luật Chứng khoán 2019). Explain, do not recommend", first(h))

    # --- sponsorship
    sp = scan(everything, SPONSOR)
    if sp and meta and not meta.get("paid_promotion"):
        r.add("BLOCK", "paid", "sponsor/affiliate wording but paid_promotion is not true in meta.json "
              "(YouTube requires the paid promotion declaration)", first(sp))
    if meta.get("paid_promotion") and not sp:
        r.add("INFO", "paid", "paid_promotion is true: also say it out loud in the video, near the start")
    sup = scan(everything, SUPPLEMENT)
    if sup and (sp or meta.get("paid_promotion")):
        if not scan(everything, SUPP_DISCLAIMER):
            r.add("BLOCK", "VN law", "sponsored food supplement without the required sentence: 'Thực phẩm này không phải "
                  "là thuốc, không có tác dụng thay thế thuốc chữa bệnh'", first(sup, 1))

    # --- kids
    k = scan(meta_lines, KIDS)
    if k and meta and not meta.get("made_for_kids"):
        r.add("WARN", "kids", "title/description speak to children but made_for_kids is false. If the video is "
              "primarily for children it must be declared", first(k, 1))

    # --- sovereignty wording
    w = scan(everything, SEA_WRONG)
    if w:
        r.add("BLOCK", "VN law", "wording that contradicts Vietnam's position on the East Sea (or names the nine-dash "
              "line). Use 'Biển Đông', 'Hoàng Sa', 'Trường Sa' - unless the line explains another side's claim", first(w))
    if scan(everything, SEA_TOPIC):
        r.add("INFO", "VN law", "the video mentions Biển Đông / Hoàng Sa / Trường Sa: every map must show the islands as "
              "Vietnam's (make maps with yt-geography/geo.py; check stock and AI footage frame by frame)")

    # --- assets & music
    if files.get("assets"):
        lines = loc_lines(files["assets"], "md")
        items = [(l, t) for l, t in lines if not t.startswith("#") and len(t) > 8]
        nc = scan(items, NC_LICENSE)
        if nc:
            r.add("BLOCK", "copyright", "non-commercial / editorial-only licence on a monetised channel", first(nc))
        unknown = [(l, t) for l, t in items if not re.search(OK_LICENSE, t, re.I) and not re.search(NC_LICENSE, t, re.I)]
        music_unknown = [x for x in unknown if re.search(MUSIC, x[1], re.I)]
        if music_unknown:
            r.add("BLOCK", "copyright", "music without a licence named (Content ID claims it; repeated claims/strikes "
                  "cost the channel)", first(music_unknown))
        rest = [x for x in unknown if x not in music_unknown]
        if rest:
            r.add("WARN", "copyright", f"{len(rest)} asset line(s) without a licence named", first(rest))
        third = scan(items, r"\b(clip|footage|tư liệu|video của|kênh|reup|re-up|tiktok|facebook)\b")
        if len(third) >= 5:
            r.add("WARN", "reused", f"{len(third)} third-party clips: monetisation needs your own commentary/analysis "
                  "to be the main thing (reused content policy)")
    else:
        r.add("WARN", "copyright", "no assets.md: every image, clip and music track should be listed with its source "
              "and licence (yt-research)")

    # --- claims
    if files.get("claims"):
        try:
            led = json.load(open(files["claims"], encoding="utf-8"))
            todo = [e for e in led if e.get("status") in (None, "", "todo") or not e.get("source")]
            if todo:
                r.add("WARN", "facts", f"{len(todo)} claim(s) without a source in the ledger (yt-research/claims.py check)")
        except Exception:
            pass
    elif files.get("script"):
        r.add("INFO", "facts", "no claims ledger: for history/economics/geography/science videos run "
              "yt-research/claims.py extract + check")

    r.add("INFO", "channel", "monetisation: 1.000 subs + 4.000 public watch hours/12 months or 10M Shorts views/90 days; "
          "for new applicants from 2027-02-01: 8.000 hours or 20M Shorts views. Check with yt-analytics ypp")
    print()
    b, w = r.show()
    print(f"\n{b} BLOCK, {w} WARN. " + ("Do not publish yet." if b else "No blockers found by the scan.")
          + " A human still reads the final video: the scan cannot see images or hear tone.")
    sys.exit(1 if b or (a.strict and w) else 0)


def cmd_words(a):
    for name in ("PROFANITY", "GRAPHIC", "DRUGS", "SEXUAL", "WEAPONS", "MEDICAL", "FINANCE", "INVEST",
                 "CLICKBAIT", "SPONSOR", "SUPPLEMENT", "KIDS", "SEA_WRONG", "NC_LICENSE"):
        print(f"{name}: {globals()[name]}\n")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("check"); s.add_argument("folder", nargs="?")
    for k in ("meta", "script", "srt", "assets", "prompts", "claims"):
        s.add_argument(f"--{k}")
    s.add_argument("--strict", action="store_true")
    s.set_defaults(fn=cmd_check)
    sub.add_parser("words").set_defaults(fn=cmd_words)
    a = p.parse_args()
    if a.cmd == "check" and not a.folder and not any(getattr(a, k) for k in ("meta", "script", "srt", "assets")):
        sys.exit("give a work folder or --meta/--script/--srt/--assets")
    a.fn(a)


if __name__ == "__main__":
    main()
