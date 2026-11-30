#!/usr/bin/env python3
"""styles.py - the TungDV AutoFlow / AutoMuse visual-style library, and standard prompts for Google
Flow (Imagen / Veo) built from it.

    python3 styles.py list                                   # 300 styles, one line each
    python3 styles.py list --category "Hoạt hình 2D"
    python3 styles.py categories
    python3 styles.py suggest "lịch sử chiến tranh Bạch Đằng" --top 8
    python3 styles.py show tai-lieu-lich-su                  # description, tags, sample media, prompts
    python3 styles.py prompt tai-lieu-lich-su --scene "Wooden stakes rise from the low tide..."
    python3 styles.py prompt anime --scene "..." --video --motion "Slow push-in..." --audio "River wind"
    python3 styles.py scenes tai-lieu-lich-su scenes.txt --ar 16:9 -o prompts.txt
    python3 styles.py scenes tai-lieu-lich-su scenes.txt --chars chars.json --format jsonl -o prompts.jsonl
    python3 styles.py sync                                   # re-download the library from tungdv.com

A standard prompt has the library's four parts:
    [NN] <style block: medium, rendering, lighting, negatives>
    <scene: subjects, environment, light, one concrete moment>
    <composition: aspect ratio, no text / logo / watermark>
and for video two more lines: "One continuous N-second ... shot. <motion>" and "Audio: ...".
[NN] is the scene number: an asset identifier the prompt tells the model not to draw, so each
generated file can be matched back to its scene.

Scene text should be written in English, concrete and visual (who, where, light, one moment).
Never paste the whole styles.json into the context: use list / suggest / show.
"""
import argparse, json, os, re, subprocess, sys, unicodedata, urllib.error, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "styles.json")
SITE = "https://tungdv.com"
LIBRARY = SITE + "/products/tungdv-auto-flow/styles"
AR_WORD = {"16:9": "Landscape", "9:16": "Portrait", "1:1": "Square", "4:3": "Landscape", "3:4": "Portrait"}
VIDEO_TAIL = ("No dialogue, no narration, no singing, no on-screen text, no captions, no logo. "
              "The number at the beginning is an asset identifier only; do not render it.")

# Topic words -> library tags/categories, so "kinh tế" finds explainer styles even though no
# style is tagged "kinh tế". Matching is accent-insensitive.
TOPICS = {
    "lich su": ["Lịch sử", "Di sản", "Di sản & cổ điển", "Hội họa truyền thống", "Ký ức", "Lịch sử mỹ thuật", "Văn hóa"],
    "chien tranh": ["Lịch sử", "Di sản & cổ điển", "Điện ảnh & chân thực"],
    "trieu dai": ["Lịch sử", "Di sản", "Hội họa truyền thống", "Văn hóa"],
    "kinh te": ["Giải thích & kiến thức", "Giáo dục", "Đồ họa kỹ thuật số", "Thiết kế", "Công nghệ"],
    "tai chinh": ["Giải thích & kiến thức", "Giáo dục", "Đồ họa kỹ thuật số"],
    "dia ly": ["Du lịch", "Thiên nhiên", "Kiến trúc", "Môi trường", "Giải thích & kiến thức"],
    "ban do": ["Giải thích & kiến thức", "Di sản & cổ điển", "Du lịch"],
    "khoa hoc": ["Khoa học", "Giải thích & kiến thức", "Giáo dục", "Kỹ thuật"],
    "cong nghe": ["Công nghệ", "Khoa học viễn tưởng", "Kỹ thuật", "Cơ khí", "3D & kỹ thuật số", "Đồ họa kỹ thuật số"],
    "vu tru": ["Khoa học", "Khoa học viễn tưởng", "Kỳ ảo"],
    "giai thich": ["Giải thích & kiến thức", "Giáo dục"],
    "truyen co tich": ["Truyện cổ", "Cổ tích", "Truyện dân gian", "Ngụ ngôn", "Truyện thiếu nhi"],
    "tre em": ["Truyện trẻ em", "Truyện thiếu nhi", "Giáo dục thiếu nhi"],
    "san pham": ["Giới thiệu sản phẩm", "Thương hiệu", "Thương mại điện tử"],
}


def key(s):
    s = unicodedata.normalize("NFD", str(s)).replace("đ", "d").replace("Đ", "D")
    return re.sub(r"\s+", " ", "".join(c for c in s if unicodedata.category(c) != "Mn").lower()).strip()


def load():
    if not os.path.exists(DATA):
        sys.exit(f"{DATA} missing. Run: python3 styles.py sync")
    with open(DATA, encoding="utf-8") as f:
        return json.load(f)


def find(styles, k):
    for s in styles:
        if s["key"] == k:
            return s
    kk = key(k)
    hits = [s for s in styles if kk in key(s["name"]) or kk == key(s["key"])]
    if len(hits) == 1:
        return hits[0]
    if hits:
        sys.exit(f"'{k}' matches {len(hits)} styles: " + ", ".join(h["key"] for h in hits[:10]))
    sys.exit(f"no style '{k}'. Try: python3 styles.py suggest \"{k}\"")


# ---------------------------------------------------------------- prompts

def compose(style, scene, n=None, ar="16:9", video=False, seconds=8, motion=None, audio=None):
    if not scene or not scene.strip():
        raise ValueError("empty scene")
    word = AR_WORD.get(ar, "Landscape")
    num = f"[{n:02d}] " if n is not None else ""
    comp = style["composition"].replace("{AR_WORD}", word).replace("{AR}", ar)
    if n is None:
        comp = comp.replace(" The leading number is an asset identifier, not visible lettering.", "")
    lines = [num + style["style"], scene.strip()]
    if not video:
        lines.append(comp)
        return "\n".join(lines)
    shot = f"One continuous {seconds}-second {word.lower()} {ar} shot."
    lines.append(f"{shot} {motion.strip() if motion else 'A slow, steady camera move; the subject stays clearly readable, then holds.'}")
    lines.append(f"Audio: {audio.strip().rstrip('.') + '.' if audio else 'Quiet natural ambience that fits the scene.'} {VIDEO_TAIL}")
    return "\n".join(lines)


def read_scenes(path):
    """One scene per line, or a script: every [ON SCREEN: ...] / [CẢNH: ...] beat becomes a scene.
    In a scenes file a line may carry video parts: scene || motion || audio."""
    with open(path, encoding="utf-8") as f:
        text = f.read()
    beats = re.findall(r"\[(?:ON SCREEN|CẢNH|SCENE|HÌNH)\s*:\s*(.+?)\]", text, flags=re.I | re.S)
    if beats:
        return [(" ".join(b.split()), None, None) for b in beats], True
    out = []
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        line = re.sub(r"^\d+[.)]\s*", "", line)
        parts = [p.strip() for p in line.split("||")]
        out.append((parts[0], parts[1] if len(parts) > 1 else None, parts[2] if len(parts) > 2 else None))
    return out, False


def with_characters(scene, chars):
    """Append the fixed description of every named character the scene mentions, so a character
    looks the same in every scene."""
    add = [f"{name}: {desc.strip().rstrip('.')}." for name, desc in chars.items()
           if re.search(r"\b" + re.escape(name) + r"\b", scene, flags=re.I)]
    return scene if not add else scene.rstrip(". ") + ". " + " ".join(add)


# ---------------------------------------------------------------- commands

def cmd_categories(a):
    styles = load()
    counts = {}
    for s in styles:
        counts[s["category"]] = counts.get(s["category"], 0) + 1
    for c, n in sorted(counts.items(), key=lambda x: -x[1]):
        print(f"  {n:>4}  {c}")


def cmd_list(a):
    styles = load()
    rows = [s for s in styles if not a.category or key(a.category) == key(s["category"])]
    if a.video_only:
        rows = [s for s in rows if s.get("video_example")]
    for s in rows:
        mark = "▶" if s.get("video_example") else " "
        print(f"  {mark} {s['key']:<34} {s['name'][:46]:<46} {s['category']}")
    print(f"{len(rows)} styles. ▶ = has a sample video prompt. Details: styles.py show <key>")


def score(s, words, topic_tags):
    hay = key(" ".join([s["name"], s["description"], s["category"]] + s["suitable_for"]))
    tags = {key(t) for t in s["suitable_for"] + [s["category"]]}
    sc = sum(3 for w in words if len(w) > 2 and w in key(" ".join(s["suitable_for"])))
    sc += sum(1 for w in words if len(w) > 2 and w in hay)
    sc += sum(4 for t in topic_tags if key(t) in tags)
    return sc


def cmd_suggest(a):
    styles = load()
    q = key(a.query)
    words = q.split()
    topic_tags = [t for k, ts in TOPICS.items() if k in q for t in ts]
    ranked = sorted(styles, key=lambda s: -score(s, words, topic_tags))
    ranked = [s for s in ranked if score(s, words, topic_tags) > 0][: a.top]
    if not ranked:
        sys.exit("no match. Try broader words, or: styles.py categories")
    for s in ranked:
        print(f"  {s['key']:<34} {s['name']}")
        print(f"      {s['description'][:120]}")
        print(f"      hợp với: {', '.join(s['suitable_for'][:5])}  [{s['category']}]")
    print("Pick one per video (or one per series). Mixing styles inside a video reads as stock footage.")


def cmd_show(a):
    s = find(load(), a.key)
    print(f"{s['name']}  ({s['key']})  [{s['category']}]")
    print(f"  {s['description']}")
    print(f"  hợp với: {', '.join(s['suitable_for'])}")
    for m in s.get("images", []):
        print(f"  ảnh mẫu: {m['url']}  ({m.get('caption', '')[:70]})")
    for m in s.get("videos", []):
        print(f"  video mẫu: {m['url']}")
    print(f"  thư viện: {LIBRARY}")
    print("\nPrompt ảnh (ví dụ của thư viện):")
    print(compose(s, s["example_scene"], n=1))
    if s.get("video_example"):
        v = s["video_example"]
        print("\nPrompt video (ví dụ của thư viện):")
        print(compose(s, s["example_scene"], n=1, video=True, seconds=v["seconds"], motion=v["motion"], audio=v["audio"]))


def cmd_prompt(a):
    s = find(load(), a.key)
    print(compose(s, a.scene, n=a.n, ar=a.ar, video=a.video, seconds=a.seconds, motion=a.motion, audio=a.audio))


def cmd_scenes(a):
    s = find(load(), a.key)
    scenes, from_script = read_scenes(a.file)
    if not scenes:
        sys.exit("no scenes found (one per line, or [ON SCREEN: ...] beats in a script)")
    chars = {}
    if a.chars:
        with open(a.chars, encoding="utf-8") as f:
            chars = json.load(f)
    nonascii = [i + 1 for i, (sc, _, _) in enumerate(scenes) if re.search(r"[À-ỹĐđ]", sc)]
    out = []
    for i, (sc, motion, audio) in enumerate(scenes, a.start):
        sc = with_characters(sc, chars)
        out.append({"n": i, "style": s["key"], "ar": a.ar, "video": a.video,
                    "prompt": compose(s, sc, n=i, ar=a.ar, video=a.video, seconds=a.seconds,
                                      motion=motion or a.motion, audio=audio or a.audio)})
    if a.format == "jsonl":
        text = "\n".join(json.dumps(o, ensure_ascii=False) for o in out) + "\n"
    else:
        text = "\n\n".join(o["prompt"] for o in out) + "\n"
    if a.output:
        if os.path.exists(a.output) and not a.force:
            sys.exit(f"{a.output} exists. Use another -o or --force.")
        with open(a.output, "w", encoding="utf-8") as f:
            f.write(text)
        print(f"Wrote {a.output}: {len(out)} {'video' if a.video else 'image'} prompts, style {s['key']}, {a.ar}"
              + (f", characters: {', '.join(chars)}" if chars else ""))
    else:
        sys.stdout.write(text)
    if from_script:
        print(f"  scenes taken from {len(out)} [ON SCREEN] beats: rewrite them as concrete English scenes "
              "for best results (scenes file, one per line)", file=sys.stderr)
    if nonascii:
        print(f"  scenes {nonascii[:10]} are in Vietnamese: Flow follows English scene text more reliably",
              file=sys.stderr)


# ---------------------------------------------------------------- sync

def http_get(url, timeout=60):
    import ssl
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (yt-skills styles sync)"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.read().decode("utf-8")
    except urllib.error.URLError as e:
        if not isinstance(getattr(e, "reason", None), ssl.SSLError):
            raise
    r = subprocess.run(["curl", "-sfL", "--max-time", str(timeout), "-A", "Mozilla/5.0", url], capture_output=True)
    if r.returncode:
        raise RuntimeError(f"curl exit {r.returncode}")
    return r.stdout.decode("utf-8")


def parse_library(html):
    """The library page ships its data as an RSC stream in rsc.push("...") calls; long strings
    (the prompts) are separate T-rows referenced as "$<hex id>"."""
    chunks = re.findall(r'\.rsc\.push\("((?:[^"\\]|\\.)*)"\)', html)
    if not chunks:
        chunks = re.findall(r'self\.__next_f\.push\(\[1,"((?:[^"\\]|\\.)*)"\]\)', html)
    data = "".join(json.loads('"' + c + '"') for c in chunks).encode("utf-8")
    texts, rows, i = {}, {}, 0
    rx = re.compile(rb"([0-9a-f]+):")
    while i < len(data):
        m = rx.match(data, i)
        if not m:
            nl = data.find(b"\n", i)
            i = len(data) if nl < 0 else nl + 1
            continue
        rid, j = m.group(1).decode(), m.end()
        if data[j:j + 1] == b"T":
            comma = data.index(b",", j)
            ln = int(data[j + 1:comma], 16)
            texts[rid] = data[comma + 1:comma + 1 + ln].decode("utf-8")
            i = comma + 1 + ln
        else:
            nl = data.find(b"\n", j)
            nl = len(data) if nl < 0 else nl
            rows[rid] = data[j:nl].decode("utf-8", "replace")
            i = nl + 1
    found = []

    def walk(o):
        if found:
            return
        if isinstance(o, dict):
            it = o.get("items")
            if isinstance(it, list) and it and isinstance(it[0], dict) and str(it[0].get("id", "")).startswith("style_"):
                found.append(it)
                return
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
    for r in rows.values():
        if '"items"' in r and "style_" in r:
            try:
                walk(json.loads(r))
            except ValueError:
                pass
    if not found:
        raise RuntimeError("style list not found in the page (did the site change?)")

    def res(v):
        if isinstance(v, str) and re.fullmatch(r"\$[0-9a-f]+", v):
            return texts.get(v[1:], "")
        return v or ""
    return [dict(x, imagePrompt=res(x.get("imagePrompt")), videoPrompt=res(x.get("videoPrompt")),
                 description=res(x.get("description"))) for x in found[0]]


def normalise(item):
    img = [l for l in item["imagePrompt"].strip().split("\n") if l.strip()]
    if len(img) < 3:
        raise ValueError(f"unexpected prompt shape in {item.get('linkKey')}")
    # last line = composition, the one before = example scene, everything above = style block
    style = re.sub(r"^\[\d+\]\s*", "", "\n".join(img[:-2])).strip()
    comp = img[-1]
    comp = re.sub(r"\b(Landscape|Portrait|Square)\b", "{AR_WORD}", comp, count=1)
    comp = re.sub(r"\b\d+:\d+\b", "{AR}", comp, count=1)
    scene = img[-2].strip()
    out = {"key": item["linkKey"], "name": item["name"], "category": item.get("category") or "",
           "description": item.get("description") or "", "suitable_for": item.get("suitableFor") or [],
           "style": style, "example_scene": scene, "composition": comp,
           "images": [{"url": SITE + m["image"]["url"] if m.get("image", {}).get("url", "").startswith("/") else m.get("image", {}).get("url", ""),
                       "caption": m.get("caption", "")} for m in item.get("images", []) if m.get("image")],
           "videos": [{"url": m.get("url", ""), "caption": m.get("caption", "")} for m in item.get("videos", [])]}
    vid = [l for l in item.get("videoPrompt", "").strip().split("\n") if l.strip()]
    if len(vid) >= 4:
        shot = next((l for l in vid if l.startswith("One continuous")), "")
        aud = next((l for l in vid if l.startswith("Audio:")), "")
        m = re.match(r"One continuous (\d+)-second \w+ [\d:]+ shot\.\s*(.*)", shot)
        if m:
            out["video_example"] = {"seconds": int(m.group(1)), "motion": m.group(2),
                                    "audio": aud[len("Audio:"):].split("No dialogue")[0].strip()}
    return out


def cmd_sync(a):
    html = http_get(LIBRARY)
    items = parse_library(html)
    styles, bad = [], []
    for it in items:
        try:
            styles.append(normalise(it))
        except ValueError as e:
            bad.append(str(e))
    old = {s["key"] for s in load()} if os.path.exists(DATA) else set()
    new = {s["key"] for s in styles}
    if a.dry_run:
        print(f"{len(styles)} styles parsed ({len(new - old)} new, {len(old - new)} removed). Nothing written.")
        return
    with open(DATA, "w", encoding="utf-8") as f:
        json.dump(styles, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print(f"Wrote {DATA}: {len(styles)} styles ({len(new - old)} new, {len(old - new)} removed, "
          f"{sum(1 for s in styles if s.get('video_example'))} with a video example)")
    for b in bad[:10]:
        print("  skipped: " + b)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("categories").set_defaults(fn=cmd_categories)
    s = sub.add_parser("list"); s.add_argument("--category"); s.add_argument("--video-only", action="store_true")
    s.set_defaults(fn=cmd_list)
    s = sub.add_parser("suggest"); s.add_argument("query"); s.add_argument("--top", type=int, default=8)
    s.set_defaults(fn=cmd_suggest)
    s = sub.add_parser("show"); s.add_argument("key"); s.set_defaults(fn=cmd_show)

    def gen(s):
        s.add_argument("--ar", default="16:9", choices=list(AR_WORD))
        s.add_argument("--video", action="store_true", help="Veo prompt (adds shot + audio lines)")
        s.add_argument("--seconds", type=int, default=8)
        s.add_argument("--motion", help="what moves and how the camera moves")
        s.add_argument("--audio", help="ambient sound only; dialogue is always excluded")
    s = sub.add_parser("prompt"); s.add_argument("key"); s.add_argument("--scene", required=True)
    s.add_argument("--n", type=int, help="scene number for the [NN] prefix"); gen(s); s.set_defaults(fn=cmd_prompt)
    s = sub.add_parser("scenes"); s.add_argument("key"); s.add_argument("file")
    s.add_argument("--chars", help='JSON {"Name": "fixed appearance"} for character consistency')
    s.add_argument("--start", type=int, default=1, help="first scene number")
    s.add_argument("--format", choices=["txt", "jsonl"], default="txt")
    s.add_argument("-o", "--output"); s.add_argument("--force", action="store_true"); gen(s)
    s.set_defaults(fn=cmd_scenes)
    s = sub.add_parser("sync"); s.add_argument("--dry-run", action="store_true"); s.set_defaults(fn=cmd_sync)
    a = p.parse_args()
    try:
        a.fn(a)
    except (ValueError, RuntimeError, urllib.error.URLError) as e:
        sys.exit(str(e))


if __name__ == "__main__":
    main()
