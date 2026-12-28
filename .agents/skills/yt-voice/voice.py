#!/usr/bin/env python3
"""voice.py - narration: check a recording, clean it, and prepare script text for a TTS voice.

    python3 voice.py analyze voice.wav                    # loudness, peaks/clipping, noise floor, pauses
    python3 voice.py analyze voice.wav --srt voice.vi.srt # + speaking rate
    python3 voice.py clean voice.wav                      # -> voice.clean.wav (denoise, de-ess, compress, -16 LUFS)
    python3 voice.py clean voice.wav --preset light       # gentler, for a quiet room / good mic
    python3 voice.py prep script.md                       # -> script.tts.txt: numbers, dates, units, abbreviations as words
    python3 voice.py prep script.md --south               # "linh" instead of "lẻ" (101 = một trăm linh một)
    python3 voice.py pace script.md --wpm 160             # how long it will run, sentences too long to read

Loudness targets: voice track -16 LUFS / true peak -1.5 dB before mixing; the final video is
normalised to -14 LUFS by yt-video loudnorm or yt-assemble. Nothing is overwritten.
"""
import argparse, json, os, re, subprocess, sys, unicodedata

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_lib"))
import ytskills as Y  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
PLAUSIBLE_NOISE = -38      # dB RMS: a room-noise floor above this is almost always quiet speech in a pause-free file
ABBR_FILE = os.path.join(HERE, "abbreviations.json")

PRESETS = {
    # highpass: rumble. afftdn: steady hiss/fan, tuned to the measured noise floor {nf}. agate: pulls
    # the pauses down (the compressor would otherwise lift the noise back up). deesser: s/x.
    # acompressor: even level. loudnorm: -16 LUFS with a true-peak ceiling.
    "light": "highpass=f=70,afftdn=nr=10:nf={nf}:tn=1,agate=threshold={thr}:range=0.4:attack=5:release=180,"
             "deesser=i=0.25,acompressor=threshold=-18dB:ratio=2:attack=10:release=120,loudnorm=I=-16:TP=-1.5:LRA=11",
    "standard": "highpass=f=80,afftdn=nr=12:nf={nf}:tn=1,agate=threshold={thr}:range=0.2:attack=5:release=150,"
                "deesser=i=0.4,acompressor=threshold=-20dB:ratio=3:attack=5:release=80:makeup=2,loudnorm=I=-16:TP=-1.5:LRA=9",
    "heavy": "highpass=f=100,afftdn=nr=20:nf={nf}:tn=1,anlmdn=s=3,agate=threshold={thr}:range=0.15:attack=5:release=120,"
             "deesser=i=0.5,acompressor=threshold=-22dB:ratio=4:attack=5:release=60:makeup=3,loudnorm=I=-16:TP=-1.5:LRA=8",
}


# ---------------------------------------------------------------- analyze / clean

def ff(args):
    return subprocess.run([Y.need("ffmpeg"), "-hide_banner", "-nostats"] + args, capture_output=True, text=True)


def loudness(path):
    r = ff(["-i", path, "-af", "loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"])
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", r.stderr, re.S)
    if not m:
        sys.exit(f"could not measure {path}: is there an audio track?")
    d = json.loads(m.group(0))
    return float(d["input_i"]), float(d["input_tp"]), float(d["input_lra"])


def stats(path):
    """Peak, RMS, clipped samples for the whole file, and a noise floor estimated as the 10th
    percentile of 100 ms RMS windows (the quiet gaps between words)."""
    r = ff(["-i", path, "-af", "astats=metadata=0:reset=0", "-f", "null", "-"])
    tail = r.stderr[r.stderr.rfind("Overall"):] if "Overall" in r.stderr else r.stderr

    def num(label):
        m = re.search(label + r":\s*(-?[\d.]+|-inf)", tail)
        return None if not m or m.group(1) == "-inf" else float(m.group(1))
    w = ff(["-i", path, "-af", "aresample=48000,asetnsamples=n=4800:p=0,astats=metadata=1:reset=1,"
            "ametadata=print:key=lavfi.astats.Overall.RMS_level:file=-", "-f", "null", "-"])
    vals = sorted(float(x) for x in re.findall(r"RMS_level=(-?[\d.]+)", w.stdout + w.stderr))
    noise = vals[len(vals) // 10] if len(vals) >= 20 else None
    speech = vals[len(vals) * 9 // 10] if len(vals) >= 20 else None
    if noise is not None and noise > PLAUSIBLE_NOISE:
        noise = None          # no real pauses in the file: the quietest windows are quiet speech, not noise
    return {"peak": num("Peak level dB"), "noise": noise, "snr": (speech - noise) if noise is not None else None,
            "rms": num("RMS level dB"),
            "clipped": num("Number of clipped samples")}


def pauses(path, thresh=-40, mind=0.35):
    r = ff(["-i", path, "-af", f"silencedetect=noise={thresh}dB:d={mind}", "-f", "null", "-"])
    ds = [float(x) for x in re.findall(r"silence_duration: ([\d.]+)", r.stderr)]
    return ds


def cmd_analyze(a):
    info = Y.probe(a.file)
    if not info["has_audio"]:
        sys.exit("no audio track")
    I, tp, lra = loudness(a.file)
    st = stats(a.file)
    ps = pauses(a.file)
    dur = info["duration"]
    print(f"{a.file}: {dur / 60:.1f} phút")
    print(f"  độ to: {I:.1f} LUFS (giọng nên ≈ -16 trước khi trộn), true peak {tp:.1f} dB, dải động {lra:.1f} LU")
    notes = []
    if tp > -0.5 or (st["peak"] is not None and st["peak"] > -0.3):
        notes.append("đỉnh chạm 0 dB: có thể đã vỡ tiếng khi thu. Hạ gain micro 6 dB và thu lại đoạn đó nếu nghe rè")
    if st.get("clipped"):
        notes.append(f"{int(st['clipped'])} mẫu bị cắt (clipping)")
    if st["noise"] is None:
        notes.append("không có đoạn im lặng đủ dài để đo nền ồn (đọc liền không nghỉ, hoặc nền ồn rất to). "
                     "Nghe thử đoạn đầu/cuối file; muốn đo chính xác thì thu thêm 3 giây im lặng ở đầu file")
    if st["noise"] is not None:
        nf = st["noise"]
        snr = st["snr"]
        notes.append(f"nền ồn ≈ {nf:.0f} dB, giọng cao hơn nền {snr:.0f} dB: " + (
            "tốt" if snr >= 40 else "chấp nhận được, dùng clean" if snr >= 25
            else "ồn rõ (quạt, điều hòa, đường phố): clean --preset heavy, tốt hơn là thu lại ở phòng yên"))
    if lra > 14:
        notes.append("dải động rộng: chỗ to chỗ nhỏ, clean sẽ nén lại")
    if I < -30:
        notes.append("rất nhỏ: thu quá xa micro hoặc gain thấp; clean nâng lên được nhưng nâng cả tiếng ồn")
    long_p = [p for p in ps if p > 1.5]
    print(f"  ngắt nghỉ: {len(ps)} lần dừng > 0,35 giây; {len(long_p)} lần > 1,5 giây"
          + (" (cắt bằng yt-edit/deadair.py)" if long_p else ""))
    if a.srt:
        words, speech = 0, 0.0
        with open(a.srt, encoding="utf-8") as f:
            for b in re.split(r"\n\s*\n", f.read().strip()):
                m = re.search(r"(\d+):(\d+):(\d+)[,.](\d+)\s*-->\s*(\d+):(\d+):(\d+)[,.](\d+)", b)
                if not m:
                    continue
                g = [int(x) for x in m.groups()]
                speech += (g[4] * 3600 + g[5] * 60 + g[6] + g[7] / 1000) - (g[0] * 3600 + g[1] * 60 + g[2] + g[3] / 1000)
                words += len(" ".join(b.splitlines()[2:]).split())
        if speech:
            wpm = words / (speech / 60)
            print(f"  tốc độ nói: {wpm:.0f} từ/phút (tiếng Việt: mỗi âm tiết một từ). "
                  + ("Nhanh: người xem mới khó theo." if wpm > 200 else "Chậm: dễ buồn ngủ, cắt khoảng lặng." if wpm < 120 else "Ổn."))
    for n_ in notes:
        print("  - " + n_)


def cmd_clean(a):
    info = Y.probe(a.file)
    if not info["has_audio"]:
        sys.exit("no audio track")
    out = a.output or os.path.splitext(a.file)[0] + ".clean.wav"
    if os.path.exists(out) and not a.force:
        sys.exit(f"{out} exists. Use -o or --force.")
    before = stats(a.file)
    measured = before["noise"] is not None
    nf = before["noise"] if measured else -55
    nf = max(-80, min(-20, nf))
    chain = PRESETS[a.preset].format(nf=f"{nf:.0f}", thr=f"{10 ** ((nf + 10) / 20):.5f}")  # gate 10 dB above the floor
    if not measured:
        print("  (không đo được nền ồn: dùng mức mặc định -55 dB, cổng tiếng ồn rất nhẹ)")
    r = subprocess.run([Y.need("ffmpeg"), "-hide_banner", "-loglevel", "error", "-y", "-i", a.file, "-vn",
                        "-af", chain, "-ar", "48000", "-ac", "1", "-c:a", "pcm_s24le", out])
    if r.returncode:
        sys.exit("ffmpeg failed")
    I, tp, _ = loudness(out)
    b, c = before["snr"], stats(out)["snr"]
    print(f"Wrote {out}  [{a.preset}; {I:.1f} LUFS, true peak {tp:.1f} dB"
          + (f"; giọng/nền ồn {b:.0f} → {c:.0f} dB" if b is not None and c is not None else "") + "]")
    print("  Nghe lại bằng tai nghe: lọc ồn mạnh làm giọng 'rè kim loại'. Nghe vậy thì dùng --preset light.")


# ---------------------------------------------------------------- Vietnamese text for TTS

DIG = ["không", "một", "hai", "ba", "bốn", "năm", "sáu", "bảy", "tám", "chín"]


def read3(n, full, odd):
    """0-999. full=True when a higher group precedes (so 5 -> 'không trăm lẻ năm')."""
    h, t, u = n // 100, (n // 10) % 10, n % 10
    out = []
    if h or full:
        out += [DIG[h], "trăm"]
    if t == 0:
        if u and (h or full):
            out += [odd, DIG[u]]
        elif u:
            out.append(DIG[u])
    elif t == 1:
        out.append("mười")
        if u:
            out.append("lăm" if u == 5 else DIG[u])
    else:
        out += [DIG[t], "mươi"]
        if u == 1:
            out.append("mốt")
        elif u == 5:
            out.append("lăm")
        elif u == 4:
            out.append("tư")
        elif u:
            out.append(DIG[u])
    return out


def num_words(n, odd="lẻ"):
    if n == 0:
        return "không"
    if n < 0:
        return "âm " + num_words(-n, odd)
    scales = ["", "nghìn", "triệu", "tỷ"]
    groups = []
    while n:
        groups.append(n % 1000)
        n //= 1000
    words, started = [], False
    for i in range(len(groups) - 1, -1, -1):
        g = groups[i]
        scale = scales[i % 3] if i < 4 else "nghìn tỷ"
        if i >= 3 and i % 3 == 0:
            scale = "tỷ"
        if g == 0:
            continue
        words += read3(g, started, odd)
        if scale:
            words.append(scale)
        started = True
    return " ".join(words)


def decimal_words(s, odd):
    whole, _, frac = s.partition(",")
    w = num_words(int(whole.replace(".", "") or 0), odd)
    if frac:
        frac = frac.rstrip("0") or "0"
        w += " phẩy " + (num_words(int(frac), odd) if len(frac) <= 2 and not frac.startswith("0")
                         else " ".join(DIG[int(c)] for c in frac))
    return w


ROMAN = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100, "M": 1000}


def roman(s):
    total, prev = 0, 0
    for ch in reversed(s):
        v = ROMAN[ch]
        total = total - v if v < prev else total + v
        prev = max(prev, v)
    return total


UNITS = [("km²", "ki-lô-mét vuông"), ("km2", "ki-lô-mét vuông"), ("m²", "mét vuông"), ("km/h", "ki-lô-mét một giờ"),
         ("km", "ki-lô-mét"), ("kg", "ki-lô-gam"), ("cm", "xen-ti-mét"), ("mm", "mi-li-mét"), ("ha", "héc-ta"),
         ("°C", "độ C"), ("MW", "mê-ga-oát"), ("kWh", "ki-lô-oát giờ"), ("GB", "gi-ga-bai"), ("USD", "đô la Mỹ"),
         ("VND", "đồng"), ("đồng", "đồng"), ("đ", "đồng"), ("tấn", "tấn"), ("m", "mét"), ("%", "phần trăm")]


def load_abbr():
    if os.path.exists(ABBR_FILE):
        with open(ABBR_FILE, encoding="utf-8") as f:
            return json.load(f)
    return {}


def prep_text(text, odd="lẻ"):
    changes = []

    def sub(rx, fn, t, flags=0):
        def rep(m):
            new = fn(m)
            if new != m.group(0):
                changes.append((m.group(0), new))
            return new
        return re.sub(rx, rep, t, flags=flags)

    t = unicodedata.normalize("NFC", text)
    t = re.sub(r"\[(?:ON SCREEN|CẢNH|SCENE|HÌNH)\s*:[^\]]*\]", "", t, flags=re.I)  # stage directions are not read
    t = re.sub(r"^#+\s*", "", t, flags=re.M)
    t = re.sub(r"[*_`>]+", "", t)
    for k, v in sorted(load_abbr().items(), key=lambda kv: -len(kv[0])):
        t = sub(r"(?<![\w])" + re.escape(k) + r"(?![\w])", lambda m, v=v: v, t)
    # dates and times first, so their digits are not read as plain numbers
    def day(m):
        return "" if m.string[max(0, m.start() - 5):m.start()].lower().endswith("ngày ") else "ngày "
    t = sub(r"\b(\d{1,2})/(\d{1,2})/(\d{3,4})\b",
            lambda m: f"{day(m)}{num_words(int(m.group(1)), odd)} tháng {'tư' if m.group(2).lstrip('0') == '4' else num_words(int(m.group(2)), odd)} năm {num_words(int(m.group(3)), odd)}", t)
    t = sub(r"\b(\d{1,2})/(\d{1,2})\b(?!/)",
            lambda m: f"{day(m)}{num_words(int(m.group(1)), odd)} tháng {'tư' if m.group(2).lstrip('0') == '4' else num_words(int(m.group(2)), odd)}"
            if 1 <= int(m.group(2)) <= 12 and 1 <= int(m.group(1)) <= 31 else m.group(0), t)
    t = sub(r"\b(\d{1,2})[:h](\d{2})\b", lambda m: f"{num_words(int(m.group(1)), odd)} giờ"
            + ("" if m.group(2) == "00" else f" {num_words(int(m.group(2)), odd)} phút"), t)
    t = sub(r"\b(thế kỷ|thế kỉ|thứ|khóa|đời)\s+((?-i:[IVXLCM]{1,7}))\b",
            lambda m: f"{m.group(1)} {num_words(roman(m.group(2)), odd)}", t, flags=re.I)
    t = sub(r"\b(\d{3,4})\s*[-–]\s*(\d{3,4})\b", lambda m: f"{m.group(1)} đến {m.group(2)}", t)
    t = sub(r"\b(\d+)\s*TCN\b", lambda m: f"{m.group(1)} trước Công nguyên", t)
    t = sub(r"\$\s?(\d+(?:[.,]\d+)*)", lambda m: f"{m.group(1)} đô la Mỹ", t)
    # numbers with units: 7,5% / 15.000đ / 1.650 km
    unit_rx = "|".join(re.escape(u) for u, _ in UNITS)
    t = sub(r"(?<![\w.,])(\d{1,3}(?:\.\d{3})+|\d+)(?:,(\d+))?\s?(" + unit_rx + r")(?![\w²])",
            lambda m: decimal_words(m.group(1) + ("," + m.group(2) if m.group(2) else ""), odd) + " "
            + dict(UNITS)[m.group(3)], t)
    t = sub(r"(?<![\w.,])(\d{1,3}(?:\.\d{3})+|\d+)(?:,(\d+))?(?![\w.,]\d)",
            lambda m: decimal_words(m.group(1) + ("," + m.group(2) if m.group(2) else ""), odd), t)
    t = re.sub(r"[ \t]+", " ", t)
    t = re.sub(r"\n{3,}", "\n\n", t).strip() + "\n"
    return t, changes


def sentences(text):
    return [s.strip() for s in re.split(r"(?<=[.!?…])\s+|\n+", text) if s.strip()]


def cmd_prep(a):
    with open(a.file, encoding="utf-8") as f:
        src = f.read()
    out_text, changes = prep_text(src, "linh" if a.south else "lẻ")
    out = a.output or os.path.splitext(a.file)[0] + ".tts.txt"
    if os.path.exists(out) and not a.force:
        sys.exit(f"{out} exists. Use -o or --force.")
    with open(out, "w", encoding="utf-8") as f:
        f.write(out_text)
    print(f"Wrote {out}: {len(changes)} chỗ đổi sang chữ")
    seen = set()
    for old, new in changes:
        if old in seen:
            continue
        seen.add(old)
        if len(seen) > a.show:
            print(f"  ... và {len(changes) - a.show} chỗ khác")
            break
        print(f"  {old!r:>18} → {new}")
    left = sorted(set(re.findall(r"\b[A-ZĐ]{2,}\b", out_text)))
    if left:
        print(f"  Chữ viết tắt còn lại (TTS có thể đánh vần sai): {', '.join(left[:15])}. "
              f"Thêm cách đọc vào {os.path.basename(ABBR_FILE)} nếu cần.")
    report_pace(out_text, a.wpm)


def report_pace(text, wpm):
    ss = sentences(text)
    words = sum(len(s.split()) for s in ss)
    longs = [s for s in ss if len(s.split()) > 35]
    mins = words / wpm
    print(f"  {words} từ ≈ {int(mins)}:{int(mins % 1 * 60):02d} ở {wpm} từ/phút; {len(ss)} câu, "
          f"{len(longs)} câu dài hơn 35 từ (khó đọc một hơi, TTS ngắt sai chỗ)")
    for s in longs[:3]:
        print(f"    - {s[:110]}...")


def cmd_pace(a):
    with open(a.file, encoding="utf-8") as f:
        text, _ = prep_text(f.read())
    report_pace(text, a.wpm)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("analyze"); s.add_argument("file"); s.add_argument("--srt"); s.set_defaults(fn=cmd_analyze)
    s = sub.add_parser("clean"); s.add_argument("file"); s.add_argument("--preset", choices=list(PRESETS), default="standard")
    s.add_argument("-o", "--output"); s.add_argument("--force", action="store_true"); s.set_defaults(fn=cmd_clean)
    s = sub.add_parser("prep"); s.add_argument("file"); s.add_argument("--south", action="store_true")
    s.add_argument("--wpm", type=int, default=160); s.add_argument("--show", type=int, default=15)
    s.add_argument("-o", "--output"); s.add_argument("--force", action="store_true"); s.set_defaults(fn=cmd_prep)
    s = sub.add_parser("pace"); s.add_argument("file"); s.add_argument("--wpm", type=int, default=160); s.set_defaults(fn=cmd_pace)
    a = p.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
