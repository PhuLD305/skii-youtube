#!/usr/bin/env python3
"""story.py - review a finished script for what keeps people watching, BEFORE you record it.

    python3 story.py check work/x/script.md --title "Vì sao Ngô Quyền thắng ở Bạch Đằng?"
    python3 story.py check script.md --title "..." --wpm 170 --target-min 8
    python3 story.py check script.md --title "..." --bench work/research/comp_tx   # vs competitors' top videos
    python3 story.py check script.md --title "..." --json

Reads the script as yt-script writes it: spoken text, with [ON SCREEN: ...] beats and optional
#/## headings (chapters). Time is estimated from the word count (default 160 syllable-words per minute).

It measures things that can be measured and says what to change. It cannot tell you whether the
idea is interesting or the story is true; it finds the usual leaks: a slow start, a promise the
video forgets, long stretches with nothing to look at, questions that are never answered, number
walls, greetings before the point. Output is grouped, each line PASS / WARN / FAIL with the number
and the fix. No single score: a script can pass everything here and still be dull.
"""
import argparse, collections, json, os, re, statistics, sys, unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
SKILLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(SKILLS, "yt-script"))
try:
    import hookscore
except Exception:
    hookscore = None

STOP = set("""và của là có không những các một cho với trong được này đã khi thì mà để từ về ra vào lại cũng như nên rồi sẽ đang bị tại hay hoặc nhưng nếu vì do theo trên dưới sau trước đến tới ở đó đây bạn mình tôi ta họ nó chúng
sao vì thế nào gì ai bao nhiêu thật video the a an of to in on for and or is are be with how why what who when""".split())
GREETING = r"\b(xin chào|chào (mừng )?(các )?bạn|chào mọi người|hello|hi guys|welcome (back )?to|trước khi (bắt đầu|vào)|hôm nay mình sẽ giới thiệu|đừng quên (đăng ký|like))\b"
CTA = r"\b(đăng ký|subscribe|bấm chuông|nhấn chuông|like (và|&) share|để lại bình luận|theo dõi kênh)\b"
TURN = r"\b(nhưng|tuy nhiên|thế nhưng|vậy mà|ngờ đâu|bất ngờ|trái lại|but|however|yet)\b"
LOOP_OPEN = r"\b(vì sao|tại sao|làm sao|bí ẩn|điều gì|chuyện gì|câu trả lời|ở cuối video|lát nữa|sẽ thấy)\b"
MARK = re.compile(r"\[(?:ON SCREEN|CẢNH|SCENE|HÌNH|HIỆN)\s*:\s*(.*?)\]", re.I | re.S)


def fold(s):
    s = unicodedata.normalize("NFD", s.lower()).replace("đ", "d")
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


def content_words(text):
    return {w for w in re.findall(r"\w+", text.lower()) if len(w) >= 3 and w not in STOP and not w.isdigit()}


def parse(path):
    """-> words (list of (word, line_no)), visuals (word index of each marker), headings (word index, text),
    sentences (text, start word index, line_no)."""
    words, visuals, heads, sents = [], [], [], []
    with open(path, encoding="utf-8") as f:
        lines = f.read().splitlines()
    fence = False
    for n, line in enumerate(lines, 1):
        s = line.strip()
        if s.startswith("```"):
            fence = not fence
            continue
        if fence or not s or set(s) <= set("-*_|: "):
            continue
        h = re.match(r"^(#{1,3})\s+(.*)", s)
        spoken_parts = []
        pos = 0
        line_start = len(words)
        for m in MARK.finditer(line):
            spoken_parts.append(line[pos:m.start()])
            visuals.append((line_start, n))     # the picture belongs to the whole beat (line), so it appears when the line starts
            pos = m.end()
        spoken_parts.append(line[pos:])
        spoken = " ".join(spoken_parts)
        spoken = re.sub(r"^[-*>\d.)\s]+(?=\S)", "", spoken) if re.match(r"^\s*([-*>]|\d+[.)])\s", spoken) else spoken
        spoken = re.sub(r"[*_`]+", "", spoken)
        if h:
            heads.append((len(words), h.group(2).strip()))
            continue
        for sent in re.split(r"(?<=[.!?…])\s+", spoken.strip()):
            toks = sent.split()
            if not toks:
                continue
            sents.append((sent.strip(), len(words), n))
            words += [(w, n) for w in toks]
    return words, visuals, heads, sents


class Out:
    def __init__(self):
        self.groups = collections.OrderedDict()

    def add(self, group, level, label, detail, fix=""):
        self.groups.setdefault(group, []).append({"level": level, "label": label, "detail": detail, "fix": fix})

    def show(self):
        icon = {"PASS": "  ok ", "WARN": " WARN", "FAIL": " FAIL", "INFO": " info"}
        for g, items in self.groups.items():
            print(f"\n{g}")
            for it in items:
                print(f"  {icon[it['level']]}  {it['label']}: {it['detail']}")
                if it["fix"] and it["level"] in ("WARN", "FAIL"):
                    print(f"          → {it['fix']}")
        c = collections.Counter(i["level"] for items in self.groups.values() for i in items)
        print(f"\n{c['PASS']} đạt, {c['WARN']} cảnh báo, {c['FAIL']} lỗi. Đạt hết vẫn chưa chắc hay: "
              "tool đo nhịp và rò rỉ, không đo ý tưởng hay độ thật của nội dung.")
        return c


def sec(n_words, wpm):
    return n_words / wpm * 60


def mmss(s):
    return f"{int(s // 60)}:{int(s % 60):02d}"


def check(a):
    words, visuals, heads, sents = parse(a.script)
    if len(words) < 60:
        sys.exit("script too short to review (under 60 spoken words)")
    wpm = a.wpm
    total_s = sec(len(words), wpm)
    mins = total_s / 60
    text = " ".join(w for w, _ in words)
    out = Out()
    G1, G2, G3, G4, G5 = ("1. MỞ ĐẦU (15 giây đầu)", "2. NHỊP HÌNH ẢNH", "3. CĂNG THẲNG VÀ VÒNG LẶP", "4. DỄ HIỂU", "5. LỜI HỨA VÀ KẾT")
    out.add("0. TỔNG QUAN", "INFO", "độ dài", f"{len(words)} từ ≈ {mmss(total_s)} ở {wpm} từ/phút, {len(sents)} câu, {len(visuals)} cảnh [ON SCREEN]"
            + (f", {len(heads)} chương" if heads else ""))
    if a.target_min:
        d = mins - a.target_min
        out.add("0. TỔNG QUAN", "PASS" if abs(d) <= max(1, a.target_min * 0.15) else "WARN", "so với mục tiêu",
                f"{mins:.1f} phút so với {a.target_min:g}", "cắt bớt đoạn lặp ý" if d > 0 else "thêm ví dụ hoặc số liệu ở đoạn mỏng nhất")

    # ---- 1. opening
    w15 = 15 * wpm // 60
    first = " ".join(w for w, _ in words[:w15])
    first30 = " ".join(w for w, _ in words[: 30 * wpm // 60])
    if re.search(GREETING, first30, re.I):
        out.add(G1, "FAIL", "chào hỏi/giới thiệu trước ý chính", f"“{first30[:90]}...”",
                "bỏ lời chào; vào thẳng cảnh, câu hỏi hoặc con số. Chào và kêu gọi để sau phút thứ 2")
    else:
        out.add(G1, "PASS", "không chào hỏi/giới thiệu ở 30 giây đầu", "")
    if hookscore:
        sc = hookscore.score(re.split(r"(?<=[.!?…])\s+", first)[0])
        verdict = sc[1]
        out.add(G1, "PASS" if verdict >= 55 else "WARN", "điểm câu mở đầu (hookscore)", f"{verdict}/100, công thức {sc[2]}"
                + " (tiếng Việt: chỉ tham khảo)", "viết 5 câu mở khác bằng `yt-script`, chọn câu điểm cao nhất")
    has_q = "?" in first or re.search(r"\b(vì sao|tại sao|làm sao|có bao giờ|bạn có biết)\b", first, re.I)
    has_n = re.search(r"\d", first)
    has_you = re.search(r"\b(bạn|các bạn)\b", first, re.I)
    got = [n_ for n_, ok in (("câu hỏi", has_q), ("con số cụ thể", has_n), ("gọi người xem", has_you)) if ok]
    out.add(G1, "PASS" if got else "WARN", "có yếu tố giữ chân trong 15 giây đầu", ", ".join(got) or "không có câu hỏi, con số, hay 'bạn'",
            "thêm một câu hỏi người xem muốn biết đáp án, hoặc một con số gây tò mò")
    if a.title:
        tw = content_words(a.title)
        hit = tw & content_words(first)
        need = max(1, len(tw) // 3)
        out.add(G1, "PASS" if len(hit) >= need else "WARN", "mở đầu xác nhận điều tiêu đề hứa",
                f"trùng {len(hit)}/{len(tw)} từ khóa tiêu đề ({', '.join(sorted(hit)) or 'không'})",
                "người bấm vì tiêu đề; 15 giây đầu phải cho họ thấy họ đến đúng chỗ")

    # ---- 2. visual rhythm
    if not visuals:
        out.add(G2, "FAIL", "không có [ON SCREEN]", "kịch bản không đánh dấu hình", "mỗi nhịp 4-8 giây cần một dòng [ON SCREEN: ...] (yt-script)")
    else:
        pos = [p for p, _ in visuals]
        first_s = sec(pos[0], wpm)
        out.add(G2, "PASS" if first_s <= 5 else "WARN", "hình đầu tiên", f"ở giây {first_s:.0f}", "đặt cảnh đầu tiên trong 5 giây đầu")
        gaps = [sec(b - a_, wpm) for a_, b in zip(pos, pos[1:])] + [sec(len(words) - pos[-1], wpm)]
        med, mx = statistics.median(gaps), max(gaps)
        out.add(G2, "PASS" if med <= 8 else "WARN", "khoảng cách trung vị giữa các hình", f"{med:.1f} giây (khuyên ≤ 8)", "thêm cảnh hoặc chia ảnh dài thành 2")
        worst = max(range(len(gaps)), key=gaps.__getitem__)
        wl = visuals[worst][1] if worst < len(visuals) else words[-1][1]
        out.add(G2, "PASS" if mx <= 14 else "FAIL" if mx > 25 else "WARN", "đoạn lâu nhất không đổi hình", f"{mx:.0f} giây quanh dòng {wl}",
                "chèn một cảnh/biểu đồ/bản đồ ở đoạn này")
        out.add(G2, "PASS" if len(visuals) / mins >= 4 else "WARN", "số cảnh mỗi phút", f"{len(visuals) / mins:.1f} (khuyên ≥ 4)", "")
        if heads:
            hs = [h[0] for h in heads] + [len(words)]
            for (hp, ht), nxt in zip(heads, hs[1:]):
                n_vis = sum(1 for p, _ in visuals if hp <= p < nxt)
                dur = sec(nxt - hp, wpm)
                if dur > 150 and n_vis / (dur / 60) < 3:
                    out.add(G2, "WARN", f"chương “{ht[:30]}”", f"{mmss(dur)} chỉ {n_vis} cảnh", "chương dài mà ít hình thì đây là chỗ người xem rời đi")

    # ---- 3. tension and loops
    turns = len(re.findall(TURN, text, re.I))
    early = " ".join(w for w, _ in words[: 180 * wpm // 60])
    turns_early = len(re.findall(TURN, early, re.I))
    out.add(G3, "PASS" if turns / mins >= 0.8 else "WARN", "bước ngoặt (nhưng/tuy nhiên/vậy mà)",
            f"{turns / mins:.1f} mỗi phút, {turns_early} trong 3 phút đầu",
            "mỗi ý chính cần một 'nhưng': chuỗi 'rồi... rồi...' là liệt kê, người xem rời ở đó")
    qs = [(s, p, n) for s, p, n in sents if "?" in s]
    cut = int(len(words) * 0.4)
    opened = [(s, p, n) for s, p, n in qs if p < cut]
    late_words = content_words(" ".join(w for w, _ in words[int(len(words) * 0.6):]))
    unclosed = []
    late_text = " ".join(w for w, _ in words[int(len(words) * 0.6):])
    answers = re.search(r"câu trả lời|đáp án|bởi vì|chính vì|đó là lý do|đó là vì sao|hóa ra|sự thật là", late_text, re.I)
    for s, p, n in opened:
        cw = content_words(s)
        if cw and len(cw & late_words) / len(cw) < 0.2 and not answers:
            unclosed.append((s, n))
    lo = len(re.findall(LOOP_OPEN, " ".join(w for w, _ in words[: 60 * wpm // 60 * 1]), re.I))
    if not opened and not lo:
        out.add(G3, "WARN", "vòng lặp mở (câu hỏi chưa trả lời)", "không có câu hỏi nào trong 40% đầu",
                "mở một câu hỏi trong phút đầu mà chỉ trả lời gần cuối: đó là lý do người xem ở lại")
    else:
        out.add(G3, "PASS", "vòng lặp mở trong 40% đầu", f"{len(opened)} câu hỏi")
        for s, n in unclosed[:3]:
            out.add(G3, "WARN", "câu hỏi có vẻ chưa được trả lời ở 40% cuối", f"dòng {n}: “{s[:70]}”",
                    "nếu cố ý bỏ lửng thì nói rõ; không thì thêm câu trả lời ở phần kết")
    qpm = len(qs) / mins
    out.add(G3, "PASS" if 0.5 <= qpm <= 5 else "WARN", "câu hỏi mỗi phút", f"{qpm:.1f}", "ít quá: nghe như bài giảng; nhiều quá: nghe như quiz" if qpm else "")

    # ---- 4. clarity
    longs = [(s, n) for s, p, n in sents if len(s.split()) > 35]
    out.add(G4, "PASS" if not longs else "WARN", "câu dài hơn 35 từ", f"{len(longs)} câu" + (f", đầu tiên ở dòng {longs[0][1]}" if longs else ""),
            "tách câu: người đọc hụt hơi, giọng AI ngắt sai chỗ")
    win, worst_n, worst_at = 100, 0, 0
    nums = [1 if re.search(r"\d", w) else 0 for w, _ in words]
    for i in range(0, max(1, len(words) - win), 20):
        c = sum(nums[i:i + win])
        if c > worst_n:
            worst_n, worst_at = c, i
    out.add(G4, "PASS" if worst_n <= 6 else "WARN", "mật độ con số", f"cao nhất {worst_n} số trong 100 từ (dòng {words[worst_at][1]})",
            "chỉ giữ 1-2 con số mỗi ý, còn lại đưa lên hình/biểu đồ")
    tri = collections.Counter(zip(*[[fold(w) for w, _ in words][i:] for i in range(3)]))
    rep = [(" ".join(t), c) for t, c in tri.most_common(8) if c >= 4 and not set(t) <= {fold(x) for x in STOP}]
    out.add(G4, "PASS" if not rep else "WARN", "cụm từ lặp lại nhiều", ", ".join(f"“{t}” ×{c}" for t, c in rep[:3]) or "không có",
            "đổi cách nói hoặc bỏ bớt")
    try:
        sys.path.insert(0, os.path.join(SKILLS, "yt-research"))
        import claims
        dense = sum(1 for s, _, _ in sents if claims.kinds(s))
        out.add(G4, "PASS" if dense / mins <= 7 else "WARN", "câu có số/năm/xếp hạng/trích dẫn", f"{dense / mins:.1f} mỗi phút ({dense} câu cần nguồn)",
                "dày quá khó theo dõi và nhiều thứ phải kiểm; chọn ý chính, lược số phụ")
    except Exception:
        pass

    # ---- 5. promise and ending
    tail = " ".join(w for w, _ in words[int(len(words) * 0.7):])
    if a.title:
        tw = content_words(a.title)
        hit = tw & content_words(tail)
        out.add(G5, "PASS" if len(hit) >= max(1, len(tw) // 3) else "WARN", "phần kết nhắc lại/trả lời điều tiêu đề hứa",
                f"trùng {len(hit)}/{len(tw)} từ khóa", "nói thẳng câu trả lời, rồi mới kêu gọi")
    ctas = [(i, m.start()) for i, m in enumerate(re.finditer(CTA, text, re.I))]
    if ctas:
        pct = ctas[0][1] / max(1, len(text)) * 100
        out.add(G5, "PASS" if pct >= 25 else "WARN", "kêu gọi đăng ký/like lần đầu", f"ở {pct:.0f}% video, {len(ctas)} lần",
                "để sau khi đã giao giá trị (≥ 25%); mỗi video một lời kêu gọi")
    last = " ".join(w for w, _ in words[-30:])
    out.add(G5, "PASS" if not re.search(r"\b(cảm ơn các bạn đã xem|hẹn gặp lại|tạm biệt)\b", last, re.I) else "WARN", "kết thúc",
            f"“…{last[-60:]}”", "kết bằng ý cuối + một việc cụ thể cho người xem (video tiếp theo), không chỉ lời tạm biệt")

    if a.bench:
        try:
            sys.path.insert(0, os.path.join(SKILLS, "yt-competitor"))
            import competitor as C, glob
            idx = json.load(open(os.path.join(a.bench, "index.json"), encoding="utf-8"))
            rows = []
            for vid, meta in idx.items():
                if meta.get("group") == "top":
                    for p in glob.glob(os.path.join(a.bench, vid + ".*.srt")):
                        r = C.analyse(C.read_srt(p), meta.get("duration"))
                        if r:
                            rows.append(r)
            if rows:
                m = lambda k: statistics.median([r[k] for r in rows if r[k] is not None])
                out.add("6. SO VỚI VIDEO TOP CỦA ĐỐI THỦ", "INFO", f"{len(rows)} video top",
                        f"họ nói {m('wpm'):.0f} từ/phút (bạn {wpm}); {m('turns_pm'):.1f} bước ngoặt/phút (bạn {turns / mins:.1f}); "
                        f"{m('questions_pm'):.1f} câu hỏi/phút (bạn {qpm:.1f}); {m('signposts'):.1f} đánh số ý/10 phút")
        except Exception as e:
            out.add("6. SO VỚI VIDEO TOP CỦA ĐỐI THỦ", "INFO", "không đọc được", str(e)[:80])

    if a.json:
        print(json.dumps(out.groups, ensure_ascii=False, indent=1))
        return 0
    c = out.show()
    return 1 if c["FAIL"] else 0


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("check"); s.add_argument("script"); s.add_argument("--title")
    s.add_argument("--wpm", type=int, default=160); s.add_argument("--target-min", type=float)
    s.add_argument("--bench", help="yt-competitor transcripts folder (index.json + .srt)"); s.add_argument("--json", action="store_true")
    s.set_defaults(fn=check)
    a = p.parse_args()
    if not os.path.isfile(a.script):
        sys.exit(f"no such file: {a.script}")
    sys.exit(a.fn(a))


if __name__ == "__main__":
    main()
