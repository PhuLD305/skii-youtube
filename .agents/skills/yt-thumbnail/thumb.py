#!/usr/bin/env python3
"""thumb.py - make YouTube thumbnails (16:9, default 1920x1080) with Vietnamese text, and check them at the sizes
viewers actually see, next to the competition.

    python3 thumb.py make bg.jpg --text "VÌ SAO THUA?" -o thumb.jpg
    python3 thumb.py make bg.jpg --text "VÌ SAO THUA?" --highlight "THUA" --side right --darken 0.6
    python3 thumb.py make bg.jpg --text "A" --text "B" --text "C" -o thumb.jpg  # thumb.a/b/c.jpg: Test & Compare
    python3 thumb.py check thumb.jpg                                           # sizes, readability, file rules
    python3 thumb.py check thumb.jpg --vs comp.json --title "Tiêu đề video"    # sheet beside competitors' thumbnails

make: crop-fills the background to 16:9, darkens the side the text sits on, sets the text in Be
Vietnam Pro Black (SIL Open Font License; downloaded once to ~/.cache/yt-skills/fonts) with a dark
outline, sizes it to fit, and writes <name>.json with the text box so `check` can measure it.
check: writes <name>.preview.png - the thumbnail at mobile-feed, desktop and sidebar size, and
(with --vs) in a grid with up to 11 thumbnails from a yt-competitor comp.json, as a viewer scrolls.
Background images: your own frame (yt-video frame), an AI image (yt-style), or licensed art.
"""
import argparse, colorsys, json, math, os, random, re, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_lib"))
import ytskills as Y  # noqa: E402

FONT_DIR = os.path.expanduser("~/.cache/yt-skills/fonts")
FONT_URL = "https://github.com/google/fonts/raw/main/ofl/bevietnampro/BeVietnamPro-Black.ttf"
FALLBACKS = ["/System/Library/Fonts/Supplemental/Arial Bold.ttf", "/Library/Fonts/Arial Unicode.ttf",
             "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "C:/Windows/Fonts/arialbd.ttf"]
W, H = 1920, 1080          # default output; --size 3840x2160 is what YouTube recommends
MAX_MB = 50                # thumbnails.set and Studio desktop limit (JPEG or PNG)
SIZES = [("feed điện thoại", 360), ("trang chủ máy tính", 320), ("cột đề xuất", 168)]


def font_path(given=None):
    if given:
        return given
    p = os.path.join(FONT_DIR, "BeVietnamPro-Black.ttf")
    if not os.path.exists(p):
        try:
            os.makedirs(FONT_DIR, exist_ok=True)
            data = Y.http_get(FONT_URL, binary=True)
            with open(p + ".part", "wb") as f:
                f.write(data)
            os.replace(p + ".part", p)
        except Exception as e:
            print(f"  (could not download Be Vietnam Pro: {e}; using a system font)", file=sys.stderr)
    if os.path.exists(p):
        return p
    for f in FALLBACKS:
        if os.path.exists(f):
            return f
    sys.exit("no font with Vietnamese glyphs found; pass --font /path/to/font.ttf")


def hexrgb(s):
    s = s.lstrip("#")
    return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4))


def cover(img, w, h, focus=0.5):
    from PIL import Image
    sw, sh = img.size
    scale = max(w / sw, h / sh)
    img = img.resize((max(w, round(sw * scale)), max(h, round(sh * scale))), Image.LANCZOS)
    x = round((img.width - w) * focus)
    y = round((img.height - h) / 2)
    return img.crop((x, y, x + w, y + h))


def wrap_words(text, font, max_w, draw, max_lines=3):
    words = text.split()
    lines, cur = [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if draw.textlength(t, font=font) <= max_w or not cur:
            cur = t
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines if len(lines) <= max_lines else None


def fit(text, fpath, max_w, max_h, draw, k=1.0):
    from PIL import ImageFont
    for size in range(int(200 * k), int(40 * k), -max(2, int(4 * k))):
        f = ImageFont.truetype(fpath, size)
        lines = wrap_words(text, f, max_w, draw)
        if not lines:
            continue
        lh = int(size * 1.08)
        if lh * len(lines) <= max_h:
            return f, lines, size, lh
    f = ImageFont.truetype(fpath, int(44 * k))
    return f, wrap_words(text, f, max_w, draw, 6) or [text], int(44 * k), int(48 * k)


def render(bg_path, text, a, out):
    from PIL import Image, ImageDraw, ImageFilter
    W, H = (int(v) for v in a.size.lower().split("x"))
    k = W / 1280                                   # all sizes below were tuned at 1280 wide
    img = Image.open(bg_path).convert("RGB")
    focus = {"left": 0.75, "right": 0.25, "center": 0.5}[a.side] if a.focus is None else a.focus
    img = cover(img, W, H, focus)
    if a.darken:
        grad = Image.new("L", (W, 1))
        for x in range(W):
            t = x / (W - 1)
            v = {"left": 1 - t, "right": t, "center": 1 - abs(t - 0.5) * 2}[a.side]
            grad.putpixel((x, 0), int(255 * a.darken * max(0.0, min(1.0, v * 1.6 - 0.2))))
        mask = grad.resize((W, H))
        img = Image.composite(Image.new("RGB", (W, H), (0, 0, 0)), img, mask)
    draw = ImageDraw.Draw(img)
    text = text.upper() if a.upper else text
    margin = int(56 * k)
    box_w = int(W * (0.86 if a.side == "center" else 0.50)) - margin
    box_h = H - 2 * margin
    fp = font_path(a.font)
    font, lines, size, lh = fit(text, fp, box_w, box_h, draw, k)
    total_h = lh * len(lines)
    y0 = (H - total_h) // 2 if a.valign == "middle" else (margin if a.valign == "top" else H - margin - total_h)
    color, hl = hexrgb(a.color), hexrgb(a.highlight_color)
    hl_words = {(w.upper() if a.upper else w).strip("?!.,:") for w in (a.highlight or "").split()}
    stroke = max(4, size // 14)
    shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    boxes = []
    for i, line in enumerate(lines):
        lw = draw.textlength(line, font=font)
        x = {"left": margin, "right": W - margin - lw, "center": (W - lw) / 2}[a.side]
        y = y0 + i * lh
        sd.text((x + size * 0.05, y + size * 0.06), line, font=font, fill=(0, 0, 0, 170))
        boxes.append((x, y, x + lw, y + lh))
    img.paste(Image.new("RGB", (W, H), (0, 0, 0)), (0, 0), shadow.filter(ImageFilter.GaussianBlur(size * 0.06)))
    draw = ImageDraw.Draw(img)
    for (x, y, _, _), line in zip(boxes, lines):
        cx = x
        for w in line.split(" "):
            fill = hl if w.strip("?!.,:") in hl_words else color
            draw.text((cx, y), w, font=font, fill=fill, stroke_width=stroke, stroke_fill=(10, 10, 10))
            cx += draw.textlength(w + " ", font=font)
    img.save(out, "JPEG", quality=a.quality, optimize=True, progressive=True)
    while os.path.getsize(out) > MAX_MB * 1024 * 1024 and a.quality > 60:
        a.quality -= 8
        img.save(out, "JPEG", quality=a.quality, optimize=True)
    meta = {"text": text, "font": os.path.basename(fp), "font_px": size, "width": W, "lines": len(lines),
            "box": [min(b[0] for b in boxes), boxes[0][1], max(b[2] for b in boxes), boxes[-1][3]],
            "color": a.color, "side": a.side, "background": os.path.abspath(bg_path)}
    with open(os.path.splitext(out)[0] + ".json", "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=1)
    return meta


def cmd_make(a):
    Y.ensure(["pillow"], __file__, modules=["PIL"])
    if not os.path.isfile(a.background):
        sys.exit(f"no such file: {a.background}")
    out = a.output or os.path.splitext(a.background)[0] + ".thumb.jpg"
    outs = [out] if len(a.text) == 1 else [re.sub(r"(\.[^.]+)$", f".{chr(97 + i)}\\1", out) for i in range(len(a.text))]
    for t, o in zip(a.text, outs):
        if os.path.exists(o) and not a.force:
            sys.exit(f"{o} exists. Use -o or --force.")
        words = len(t.split())
        m = render(a.background, t, a, o)
        kb = os.path.getsize(o) / 1024
        print(f"Wrote {o}  [{a.size}, {kb:.0f} KB, chữ {m['font_px']}px, {m['lines']} dòng]"
              + (f"  ! {words} từ: thumbnail đọc được thường ≤ 4-5 từ" if words > 5 else ""))
    if len(outs) > 1:
        print("  Test & Compare trong Studio nhận tối đa 3 thumbnail. Chỉ đổi MỘT thứ giữa các bản (chữ, hoặc màu, hoặc ảnh).")


def pixels(img):
    """All pixels as tuples (getdata() is deprecated from Pillow 12)."""
    f = getattr(img, "get_flattened_data", None)
    return list(f()) if f else list(img.getdata())


def luminance(rgb):
    def ch(c):
        c = c / 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = rgb
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)


def contrast(c1, c2):
    a, b = sorted((luminance(c1), luminance(c2)), reverse=True)
    return (a + 0.05) / (b + 0.05)


def image_stats(img):
    from PIL import ImageFilter, ImageStat
    small = img.convert("RGB").resize((160, 90))
    st = ImageStat.Stat(small)
    hsv = [colorsys.rgb_to_hsv(*(c / 255 for c in px)) for px in pixels(small)]
    sat = sum(s for _, s, _ in hsv) / len(hsv)
    edges = ImageStat.Stat(small.convert("L").filter(ImageFilter.FIND_EDGES)).mean[0] / 255
    return {"brightness": sum(st.mean) / 3 / 255, "saturation": sat, "clutter": edges, "mean": st.mean}


def competitor_ids(path, channel=None, n=11):
    with open(path, encoding="utf-8") as f:
        d = json.load(f)
    vids = []
    for ch in d.get("channels", []):
        if ch.get("mine") or (channel and channel.lower() not in ch["name"].lower()):
            continue
        vs = [v for v in ch["videos"] if v.get("kind") == "long" and v.get("views")]
        vs.sort(key=lambda v: -v["views"])
        vids += [(v["id"], v["title"], ch["name"]) for v in vs[:4]]
    random.Random(7).shuffle(vids)
    return vids[:n]


def cmd_check(a):
    Y.ensure(["pillow"], __file__, modules=["PIL"])
    from PIL import Image, ImageDraw, ImageFont
    img = Image.open(a.thumb).convert("RGB")
    issues = []
    w, h = img.size
    kb = os.path.getsize(a.thumb) / 1024
    if abs(w / h - 16 / 9) > 0.02:
        issues.append(f"tỉ lệ {w}x{h} không phải 16:9: YouTube sẽ thêm viền đen (Shorts: 9:16)")
    if w < 640:
        issues.append(f"rộng {w}px: dưới mức tối thiểu 640px")
    elif w < 1280:
        issues.append(f"rộng {w}px: YouTube khuyên càng lớn càng tốt (3840x2160); ảnh nhỏ bị mờ trên TV")
    if kb > MAX_MB * 1024:
        issues.append(f"{kb / 1024:.0f} MB: quá giới hạn {MAX_MB} MB")
    if not a.thumb.lower().endswith((".jpg", ".jpeg", ".png")):
        issues.append("upload qua API chỉ nhận JPEG hoặc PNG")
    side = os.path.splitext(a.thumb)[0] + ".json"
    meta = json.load(open(side, encoding="utf-8")) if os.path.exists(side) else None
    st = image_stats(img)
    print(f"{a.thumb}: {w}x{h}, {kb:.0f} KB; sáng {st['brightness']:.0%}, bão hòa màu {st['saturation']:.0%}, "
          f"độ rối {st['clutter']:.0%}")
    if meta:
        px_small = meta["font_px"] * 168 / meta.get("width", 1280)
        x0, y0, x1, y1 = [int(v) for v in meta["box"]]
        region = img.crop((max(0, x0), max(0, y0), min(w, x1), min(h, y1))).resize((40, 20))
        px = pixels(region)
        bg = tuple(sorted(px, key=luminance)[len(px) // 2])
        c = contrast(hexrgb(meta["color"]), bg)
        words = len(meta["text"].split())
        print(f"  chữ “{meta['text']}”: {words} từ, {meta['lines']} dòng; cao {px_small:.0f}px ở cột đề xuất; "
              f"tương phản với nền ≈ {c:.1f}:1 (có viền đen hỗ trợ)")
        if px_small < 11:
            issues.append(f"chữ chỉ cao {px_small:.0f}px ở cỡ 168px: bớt chữ để chữ to hơn")
        if words > 5:
            issues.append(f"{words} từ: người xem lướt chỉ đọc được 3-4 từ")
        if c < 3:
            issues.append("chữ gần màu nền: tăng --darken hoặc đổi màu chữ")
        if a.title:
            tw = {x.lower().strip("?!.,:") for x in a.title.split()}
            same = [x for x in meta["text"].split() if x.lower().strip("?!.,:") in tw and len(x) > 2]
            if len(same) >= max(2, words // 2):
                issues.append(f"chữ trên thumbnail lặp lại tiêu đề ({', '.join(same)}): thumbnail nên nói điều tiêu đề chưa nói (yt-package)")
    else:
        print("  (không có file .json của make: không đo được chữ; chỉ kiểm kích thước và màu)")
    if st["clutter"] > 0.22:
        issues.append("ảnh rất rối: ở cỡ nhỏ khó nhìn ra chủ thể; chọn ảnh có 1 chủ thể rõ, nền đơn giản")
    if st["brightness"] < 0.18:
        issues.append("ảnh rất tối: dễ chìm trong giao diện tối của YouTube")

    # preview sheet
    scale = 2
    pad, gap = 24 * scale, 16 * scale
    tiles = []
    for label, tw in SIZES:
        tiles.append((label, img.resize((tw * scale, round(tw * scale * 9 / 16)), Image.LANCZOS)))
    sheet_w = sum(t.width for _, t in tiles) + gap * (len(tiles) - 1) + 2 * pad
    sheet_h = max(t.height for _, t in tiles) + 2 * pad + 30 * scale
    grid, comp = None, []
    if a.vs:
        comp = competitor_ids(a.vs, a.channel)
        thumbs = []
        for vid, title, ch in comp:
            try:
                data = Y.http_get(f"https://i.ytimg.com/vi/{vid}/mqdefault.jpg", binary=True)
                import io
                thumbs.append(Image.open(io.BytesIO(data)).convert("RGB"))
            except Exception:
                continue
        pos = random.Random(3).randrange(len(thumbs) + 1) if thumbs else 0
        cells = thumbs[:pos] + [img] + thumbs[pos:]
        cols, cw = 4, 320 * scale
        ch_ = round(cw * 9 / 16)
        rows = math.ceil(len(cells) / cols)
        grid = Image.new("RGB", (cols * cw + (cols + 1) * gap, rows * ch_ + (rows + 1) * gap), (15, 15, 15))
        for i, c in enumerate(cells):
            gx, gy = gap + (i % cols) * (cw + gap), gap + (i // cols) * (ch_ + gap)
            grid.paste(c.resize((cw, ch_), Image.LANCZOS), (gx, gy))
            if c is img:
                ImageDraw.Draw(grid).rectangle((gx - 6, gy - 6, gx + cw + 6, gy + ch_ + 6), outline=(255, 210, 0), width=6)
        dist = []
        me = st["mean"]
        for t in thumbs:
            m = image_stats(t)["mean"]
            dist.append(math.dist(me, m))
        if dist and min(dist) < 18:
            issues.append("màu chủ đạo gần giống một thumbnail đối thủ: dễ bị lướt qua như cùng một video")
    total_h = sheet_h + (grid.height + pad if grid else 0)
    sheet = Image.new("RGB", (max(sheet_w, grid.width if grid else 0), total_h), (15, 15, 15))
    d = ImageDraw.Draw(sheet)
    try:
        lf = ImageFont.truetype(font_path(None), 13 * scale)
    except Exception:
        lf = ImageFont.load_default()
    x = pad
    for label, t in tiles:
        sheet.paste(t, (x, pad))
        d.text((x, pad + t.height + 6 * scale), f"{label} ({t.width // scale}px)", fill=(200, 200, 200), font=lf)
        x += t.width + gap
    if grid:
        sheet.paste(grid, (0, sheet_h))
    out = os.path.splitext(a.thumb)[0] + ".preview.png"
    sheet.save(out)
    print(f"  preview: {out}" + (f" (thumbnail của bạn có viền vàng giữa {len(comp)} thumbnail đối thủ)" if grid else ""))
    for i in issues:
        print("  - " + i)
    if not issues:
        print("  Không thấy lỗi kỹ thuật. Mở preview: nhìn 1 giây ở cỡ nhỏ nhất, có hiểu video nói gì không?")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("make"); s.add_argument("background")
    s.add_argument("--text", action="append", required=True, help="repeat for A/B/C variants")
    s.add_argument("--highlight", help="word(s) to colour differently")
    s.add_argument("--side", choices=["left", "right", "center"], default="left")
    s.add_argument("--valign", choices=["top", "middle", "bottom"], default="middle")
    s.add_argument("--color", default="#FFFFFF"); s.add_argument("--highlight-color", default="#FFD400")
    s.add_argument("--darken", type=float, default=0.55, help="0-1: darken the text side of the image")
    s.add_argument("--focus", type=float, help="0-1: horizontal crop position (default: away from the text)")
    s.add_argument("--no-upper", dest="upper", action="store_false")
    s.add_argument("--font"); s.add_argument("--quality", type=int, default=90)
    s.add_argument("--size", default="1920x1080", help="output size; 3840x2160 is YouTube's recommendation")
    s.add_argument("-o", "--output"); s.add_argument("--force", action="store_true")
    s.set_defaults(fn=cmd_make)
    s = sub.add_parser("check"); s.add_argument("thumb")
    s.add_argument("--vs", help="comp.json from yt-competitor: compare against their thumbnails")
    s.add_argument("--channel", help="only this competitor"); s.add_argument("--title")
    s.set_defaults(fn=cmd_check)
    a = p.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
