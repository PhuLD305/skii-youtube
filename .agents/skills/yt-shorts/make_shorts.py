#!/usr/bin/env python3
"""make_shorts.py - cut vertical 9:16 Shorts out of a long video with ffmpeg.

    python3 make_shorts.py video.mp4 --spans "00:42-01:20,03:05-03:50=mèo-rơi"
    python3 make_shorts.py video.mp4 --spans-file picks.json --srt transcript.srt
    python3 make_shorts.py video.mp4 --spans "42-80" --mode fit --dry-run

yt-shorts decides WHICH moments are worth cutting; this makes the files. For each span it writes
shorts_output/<video>_short01.mp4 (1080x1920, h264 + aac, loudness-normalised) and, when you give
it the transcript, <video>_short01.srt with the times shifted so 0:00 is the first frame of the clip.
The original is never touched.

Spans: "start-end" or "start-end=name", comma separated (so a name cannot contain a comma). A time
is seconds (42, 42.5), MM:SS or HH:MM:SS.
A spans file is either JSON [{"start": "00:42", "end": "01:20", "name": "cat-fall"}, ...] or plain
lines "start end [name]". Names become part of the file name.

Framing (--mode):
  crop   the default. Takes a 9:16 slice out of the 16:9 frame. --focus 0..1 moves the slice left
         to right (0.5 is centre). Check the result: anything outside the slice is gone.
  fit    keeps the whole frame, centred over a blurred copy of itself. Use it for screen recordings,
         charts and anything where the edges matter.
A source that is already vertical is only scaled.

This ffmpeg build may lack drawtext/subtitles, so captions are exported as .srt rather than burned
in. Upload the .srt with the Short or burn it in with your editor.
"""
import json, os, re, shutil, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "yt-edit"))
sys.path.insert(0, os.path.join(HERE, "..", "yt-script"))
from deadair import load as load_cues  # noqa: E402  (same transcript parser as every other tool)
import ytlang  # noqa: E402

W, H = 1080, 1920


def need(tool):
    p = shutil.which(tool)
    if not p:
        sys.exit(f"{tool} not found on PATH. macOS: brew install ffmpeg")
    return p


def parse_time(s):
    s = str(s).strip().replace(",", ".")
    if not re.fullmatch(r"\d+(\.\d+)?(:\d+(\.\d+)?){0,2}", s):
        raise ValueError(f"bad time: {s!r} (use seconds, MM:SS or HH:MM:SS)")
    t = 0.0
    for part in s.split(":"):
        t = t * 60 + float(part)
    return t


def mmss(t):
    t = int(t)
    return f"{t // 60}:{t % 60:02d}"


def slug(text, lower=True):
    # keep Vietnamese letters, drop anything unsafe in a file name
    t = ytlang.nfc(text).strip()
    s = re.sub(r"[^\w-]+", "-", t.lower() if lower else t, flags=re.UNICODE).strip("-_")
    return s[:40]


def read_spans(a):
    spans = []
    if "--spans" in a:
        for part in a[a.index("--spans") + 1].split(","):
            if not part.strip():
                continue
            m = re.fullmatch(r"\s*(\d[\d:.]*)\s*-\s*(\d[\d:.]*)\s*(?:=\s*(.*))?", part)
            if not m:
                sys.exit(f'bad span {part!r}. Use "start-end" or "start-end=name", e.g. "00:42-01:20=cat-fall"')
            spans.append({"start": parse_time(m.group(1)), "end": parse_time(m.group(2)), "name": m.group(3) or ""})
    if "--spans-file" in a:
        path = a[a.index("--spans-file") + 1]
        raw = open(path, encoding="utf-8-sig").read()
        if raw.lstrip().startswith(("[", "{")):
            data = json.loads(raw)
            data = data.get("shorts", data.get("spans", [])) if isinstance(data, dict) else data
            for d in data:
                spans.append({"start": parse_time(d["start"]), "end": parse_time(d["end"]),
                              "name": str(d.get("name", d.get("title", "")))})
        else:
            for line in raw.splitlines():
                bits = line.split(None, 2)
                if len(bits) >= 2 and not line.lstrip().startswith("#"):
                    spans.append({"start": parse_time(bits[0]), "end": parse_time(bits[1]),
                                  "name": bits[2] if len(bits) > 2 else ""})
    return spans


def probe(video):
    r = subprocess.run(
        [need("ffprobe"), "-v", "error", "-select_streams", "v:0", "-show_entries",
         "stream=width,height:stream_tags=rotate:stream_side_data=rotation:format=duration",
         "-of", "json", video], capture_output=True, text=True)
    if r.returncode:
        sys.exit("ffprobe could not read the video:\n" + r.stderr.strip())
    d = json.loads(r.stdout)
    st = (d.get("streams") or [{}])[0]
    w, h = int(st.get("width", 0)), int(st.get("height", 0))
    rot = st.get("tags", {}).get("rotate")
    for sd in st.get("side_data_list", []) or []:
        rot = sd.get("rotation", rot)
    if rot is not None and abs(int(float(rot))) % 180 == 90:
        w, h = h, w  # ffmpeg auto-rotates, so the filters see the rotated frame
    has_audio = bool(subprocess.run(
        [need("ffprobe"), "-v", "error", "-select_streams", "a", "-show_entries", "stream=index",
         "-of", "csv=p=0", video], capture_output=True, text=True).stdout.strip())
    return w, h, float(d["format"]["duration"]), has_audio


def video_filter(w, h, mode, focus):
    if h / w >= 16 / 9 - 0.01:                      # already vertical (or taller)
        return (f"[0:v]scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,"
                f"crop={W}:{H},setsar=1,format=yuv420p[v]")
    if mode == "fit":
        return (f"[0:v]split[bg][fg];"
                f"[bg]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},boxblur=40:6[b];"
                f"[fg]scale={W}:-2:flags=lanczos[f];"
                f"[b][f]overlay=(W-w)/2:(H-h)/2,setsar=1,format=yuv420p[v]")
    return (f"[0:v]crop=w='min(iw,ih*9/16)':h=ih:x='(iw-min(iw,ih*9/16))*{focus}':y=0,"
            f"scale={W}:{H}:flags=lanczos,setsar=1,format=yuv420p[v]")


def write_srt(cues, start, end, path):
    rows = []
    for s, e, text in cues:
        if e <= start or s >= end:
            continue
        rows.append((max(s, start) - start, min(e, end) - start, text))
    if not rows:
        return 0

    def ts(x):
        ms = int(round(x * 1000))
        return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"

    with open(path, "w", encoding="utf-8") as f:
        for i, (s, e, text) in enumerate(rows, 1):
            f.write(f"{i}\n{ts(s)} --> {ts(e)}\n{text}\n\n")
    return len(rows)


def main():
    a = sys.argv[1:]
    if not a or a[0] in ("-h", "--help"):
        print(__doc__); sys.exit(0 if a else 1)
    value_flags = {"--spans", "--spans-file", "--srt", "--mode", "--focus", "--out", "--crf"}
    pos = [x for i, x in enumerate(a) if not x.startswith("-") and (i == 0 or a[i - 1] not in value_flags)]
    if not pos:
        print(__doc__); sys.exit(1)
    video = pos[0]
    if not os.path.exists(video):
        sys.exit(f"no such video: {video}")
    spans = read_spans(a)
    if not spans:
        sys.exit("no spans given. Use --spans \"00:42-01:20\" or --spans-file picks.json")
    mode = a[a.index("--mode") + 1] if "--mode" in a else "crop"
    if mode not in ("crop", "fit"):
        sys.exit("--mode must be crop or fit")
    focus = float(a[a.index("--focus") + 1]) if "--focus" in a else 0.5
    if not 0 <= focus <= 1:
        sys.exit("--focus must be between 0 and 1")
    outdir = a[a.index("--out") + 1] if "--out" in a else "shorts_output"
    crf = a[a.index("--crf") + 1] if "--crf" in a else "20"
    dry, norm, fast = "--dry-run" in a, "--no-loudnorm" not in a, "--fast" in a
    cues = load_cues(a[a.index("--srt") + 1]) if "--srt" in a else None

    w, h, dur, has_audio = probe(video)
    stem = slug(os.path.splitext(os.path.basename(video))[0], lower=False) or "video"
    print(f"  {video}: {w}x{h}, {dur:.1f}s, mode={mode}" + ("" if has_audio else ", no audio"))
    plan = []
    for i, sp in enumerate(spans, 1):
        s, e = sp["start"], min(sp["end"], dur)
        if e <= s or s >= dur:
            print(f"  short {i}: skipped, {mmss(sp['start'])}-{mmss(sp['end'])} is outside the {mmss(dur)} video")
            continue
        length = e - s
        note = "" if 8 <= length <= 60 else "   <- outside the 8-60s range the Shorts skill recommends"
        name = slug(sp["name"])
        base = f"{stem}_short{i:02d}" + (f"_{name}" if name else "")
        plan.append((i, s, e, base))
        print(f"  short {i}: {mmss(s)} -> {mmss(e)}  ({length:.1f}s)  {base}.mp4{note}")
    if not plan:
        sys.exit("nothing to cut")
    if dry:
        return
    os.makedirs(outdir, exist_ok=True)

    vf = video_filter(w, h, mode, focus)
    done = 0
    for i, s, e, base in plan:
        length = e - s
        out = os.path.join(outdir, base + ".mp4")
        graph = vf
        maps = ["-map", "[v]"]
        acodec = []
        if has_audio:
            af = "[0:a]aresample=48000"
            if norm:
                af += ",loudnorm=I=-14:TP=-1.5:LRA=11"
            fo = max(0.0, length - 0.15)
            af += f",afade=t=in:st=0:d=0.1,afade=t=out:st={fo:.3f}:d=0.15[a]"
            graph = vf + ";" + af
            maps += ["-map", "[a]"]
            acodec = ["-c:a", "aac", "-b:a", "160k", "-ar", "48000"]
        venc = ["-c:v", "h264_videotoolbox", "-b:v", "10M"] if fast else \
               ["-c:v", "libx264", "-preset", "medium", "-crf", crf]
        cmd = [need("ffmpeg"), "-y", "-hide_banner", "-loglevel", "error", "-ss", f"{s:.3f}", "-t", f"{length:.3f}",
               "-i", video, "-filter_complex", graph, *maps, *venc, *acodec, "-r", "30",
               "-movflags", "+faststart", out]
        r = subprocess.run(cmd)
        if r.returncode:
            print(f"  short {i}: ffmpeg failed"); continue
        extra = ""
        if cues:
            n = write_srt(cues, s, e, os.path.join(outdir, base + ".srt"))
            extra = f" + {base}.srt ({n} lines)" if n else " (no transcript lines in this span)"
        print(f"  wrote {out}{extra}")
        done += 1
    print(f"\n  {done}/{len(plan)} Shorts written to {outdir}/. Watch each one before posting: "
          f"check the first frame, the crop and the last line.")


if __name__ == "__main__":
    main()
