#!/usr/bin/env python3
"""assemble.py - build a narrated video from scenes (AI images, Veo clips, charts, maps) timed to
the voice-over.

    python3 assemble.py plan --srt voice.vi.srt --scenes images/ -o timeline.json
    python3 assemble.py check timeline.json --audio voice.wav
    python3 assemble.py render timeline.json --audio voice.wav -o joined.mp4
    python3 assemble.py render timeline.json --audio voice.wav --music bgm.mp3 --subs voice.vi.srt -o final.mp4
    python3 assemble.py render timeline.json --audio voice.wav --size 1080x1920 -o short.mp4   # vertical

plan: takes the scene files in name order (01.png, 02.png ... matching yt-style's [NN] prompt
numbers; .jpg .png .webp .mp4 .mov), and cuts the narration into that many spans, always on a pause
between subtitle cues so a picture never changes mid-sentence. Writes timeline.json:
    [{"n": 1, "file": "images/01.png", "start": 0.0, "end": 5.4, "motion": "zoom-in",
      "fit": "cover", "text": "first words of the narration in this span"}, ...]
Edit it freely (move a boundary, change a motion, swap a file) and run check.
motion: zoom-in | zoom-out | pan-left | pan-right | pan-up | pan-down | none (still images);
video clips always play (looped if shorter than their span, trimmed if longer).
fit: cover (crop to fill) | contain (whole picture on a blurred copy of itself; for charts, maps,
screenshots, and 16:9 images in a 9:16 video). Files named *chart*, *map*, *bando*, *screen* get
contain and no motion automatically, so labels and the source line stay in frame.

render: each scene is encoded once to .assemble_cache/ (re-renders only what changed), joined
without re-encoding, then narration (+ ducked music) is mixed and normalised to -14 LUFS.
--subs adds the .srt as a soft subtitle track; YouTube captions are uploaded separately (yt-upload).
"""
import argparse, hashlib, json, os, re, subprocess, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_lib"))
import ytskills as Y  # noqa: E402

IMG = (".jpg", ".jpeg", ".png", ".webp", ".bmp")
VID = (".mp4", ".mov", ".m4v", ".webm", ".mkv")
MOTIONS = ["zoom-in", "pan-right", "zoom-out", "pan-left"]
ALL_MOTIONS = MOTIONS + ["pan-up", "pan-down", "none"]
ZOOM = 0.10            # 10% over the span: visible but calm


def read_srt(path):
    with open(path, encoding="utf-8-sig") as f:
        blocks = re.split(r"\n\s*\n", f.read().strip())
    cues = []
    for b in blocks:
        m = re.search(r"(\d+):(\d+):(\d+)[,.](\d+)\s*-->\s*(\d+):(\d+):(\d+)[,.](\d+)", b)
        if not m:
            continue
        g = [int(x) for x in m.groups()]
        s = g[0] * 3600 + g[1] * 60 + g[2] + g[3] / 1000
        e = g[4] * 3600 + g[5] * 60 + g[6] + g[7] / 1000
        lines = b.splitlines()
        k = next(i for i, l in enumerate(lines) if "-->" in l)
        cues.append((s, e, " ".join(l.strip() for l in lines[k + 1:])))
    if not cues:
        sys.exit(f"no cues in {path}")
    return cues


def scene_files(folder):
    fs = [os.path.join(folder, f) for f in os.listdir(folder) if f.lower().endswith(IMG + VID)
          and not f.startswith(".")]

    def key(p):
        m = re.search(r"(\d+)", os.path.basename(p))
        return (int(m.group(1)) if m else 10 ** 6, os.path.basename(p))
    return sorted(fs, key=key)


# ---------------------------------------------------------------- plan / check

def cmd_plan(a):
    cues = read_srt(a.srt)
    files = scene_files(a.scenes) if os.path.isdir(a.scenes) else [a.scenes]
    if not files:
        sys.exit(f"no images or clips in {a.scenes}")
    end_total = a.duration or cues[-1][1]
    n = len(files)
    # candidate cut points: the middle of each pause between cues (and 0 / the end)
    # cut points: pauses between cues (preferred), then commas/full stops inside a cue, placed by
    # their character position (good enough for a picture change; never mid-word)
    cand = [((cues[i][1] + cues[i + 1][0]) / 2, 0.0) for i in range(len(cues) - 1)]
    for s, e, t in cues:
        for m in re.finditer(r"[.!?…;:,]\s", t):
            cand.append((s + (e - s) * (m.end() / max(len(t), 1)), 1.5 if t[m.start()] == "," else 0.8))
    cand.sort()
    chosen = [0.0]
    for k in range(1, n):
        target = end_total * k / n
        ok = [(c, pen) for c, pen in cand if chosen[-1] + 1.2 < c < end_total - 1.2]
        if not ok:
            break
        best = min(ok, key=lambda cp: abs(cp[0] - target) + cp[1])[0]
        chosen.append(best)
        cand = [cp for cp in cand if cp[0] > best]
    chosen.append(end_total)
    if len(chosen) - 1 < n:
        print(f"  only {len(chosen) - 1} spans fit between pauses for {n} files; the last "
              f"{n - (len(chosen) - 1)} file(s) are not used. Add pauses, or fewer scenes.", file=sys.stderr)
    tl = []
    for i in range(len(chosen) - 1):
        s, e = chosen[i], chosen[i + 1]
        f = files[i]
        words = " ".join(t for cs, ce, t in cues if cs < e and ce > s)
        is_vid = f.lower().endswith(VID)
        contain = bool(re.search(r"(chart|map|bando|bieu-do|screen)", os.path.basename(f), re.I))
        tl.append({"n": i + 1, "file": os.path.relpath(f, os.path.dirname(os.path.abspath(a.output)) or "."),
                   "start": round(s, 3), "end": round(e, 3),
                   # charts/maps keep their edges (source line, labels): no zoom or pan
                   "motion": "none" if is_vid or contain else MOTIONS[i % len(MOTIONS)],
                   "fit": "contain" if contain else "cover",
                   "text": words[:120]})
    if os.path.exists(a.output) and not a.force:
        sys.exit(f"{a.output} exists. Use another -o or --force.")
    with open(a.output, "w", encoding="utf-8") as fh:
        json.dump(tl, fh, ensure_ascii=False, indent=1)
    lens = [x["end"] - x["start"] for x in tl]
    print(f"Wrote {a.output}: {len(tl)} scenes over {end_total:.1f}s; "
          f"{min(lens):.1f}-{max(lens):.1f}s each (avg {sum(lens) / len(lens):.1f}s)")
    check_timeline(tl, os.path.dirname(os.path.abspath(a.output)), end_total)


def check_timeline(tl, base, audio_dur=None):
    problems, warns = [], []
    prev_end = 0.0
    for x in tl:
        f = os.path.join(base, x["file"]) if not os.path.isabs(x["file"]) else x["file"]
        d = x["end"] - x["start"]
        if not os.path.isfile(f):
            problems.append(f"scene {x['n']}: file not found: {x['file']}")
        if d <= 0:
            problems.append(f"scene {x['n']}: ends before it starts")
        if abs(x["start"] - prev_end) > 0.05:
            problems.append(f"scene {x['n']}: {'gap' if x['start'] > prev_end else 'overlap'} of "
                            f"{abs(x['start'] - prev_end):.2f}s before it")
        if x.get("motion", "none") not in ALL_MOTIONS:
            problems.append(f"scene {x['n']}: unknown motion {x.get('motion')}")
        if x.get("fit", "cover") not in ("cover", "contain"):
            problems.append(f"scene {x['n']}: fit must be cover or contain")
        if d < 1.5:
            warns.append(f"scene {x['n']}: only {d:.1f}s - a flash, hard to see")
        if d > 10 and not x["file"].lower().endswith(VID):
            warns.append(f"scene {x['n']}: one still image for {d:.0f}s - viewers drift; split it or add a second image")
        prev_end = x["end"]
    if audio_dur and abs(prev_end - audio_dur) > 0.3:
        warns.append(f"timeline ends at {prev_end:.1f}s, narration is {audio_dur:.1f}s: render stretches/trims the last scene")
    for p in problems:
        print("  ERROR " + p)
    for w in warns[:12]:
        print("  warn  " + w)
    if not problems and not warns:
        print("  timeline OK")
    return not problems


def cmd_check(a):
    with open(a.timeline, encoding="utf-8") as f:
        tl = json.load(f)
    dur = Y.probe(a.audio)["duration"] if a.audio else None
    ok = check_timeline(tl, os.path.dirname(os.path.abspath(a.timeline)), dur)
    sys.exit(0 if ok else 1)


# ---------------------------------------------------------------- render

def motion_expr(m, frames):
    N = max(frames - 1, 1)
    p = f"(on/{N})"
    z0, z1 = 1.0, 1.0 + ZOOM
    c_x, c_y = "iw/2-(iw/zoom/2)", "ih/2-(ih/zoom/2)"
    if m == "zoom-in":
        return f"{z0}+{ZOOM}*{p}", c_x, c_y
    if m == "zoom-out":
        return f"{z1}-{ZOOM}*{p}", c_x, c_y
    if m == "pan-right":
        return f"{z1}", f"(iw-iw/zoom)*{p}", c_y
    if m == "pan-left":
        return f"{z1}", f"(iw-iw/zoom)*(1-{p})", c_y
    if m == "pan-down":
        return f"{z1}", c_x, f"(ih-ih/zoom)*{p}"
    if m == "pan-up":
        return f"{z1}", c_x, f"(ih-ih/zoom)*(1-{p})"
    return "1", "0", "0"


def scene_filter(x, W, H, fps, frames, is_vid):
    fit = x.get("fit", "cover")
    if fit == "contain":
        base = (f"split[a][b];[a]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},gblur=sigma=30,"
                f"eq=brightness=-0.08[bg];[b]scale={W}:{H}:force_original_aspect_ratio=decrease[fg];"
                f"[bg][fg]overlay=(W-w)/2:(H-h)/2,setsar=1")
    else:
        base = f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setsar=1"
    if is_vid or x.get("motion", "none") == "none":
        return f"{base},fps={fps},format=yuv420p"
    # render the still at 2x, then zoompan down: sub-pixel steps instead of 1-pixel jitter
    z, px, py = motion_expr(x["motion"], frames)
    big = base.replace(f"{W}:{H}", f"{W * 2}:{H * 2}")
    return (f"{big},zoompan=z='{z}':x='{px}':y='{py}':d={frames}:s={W}x{H}:fps={fps},"
            f"format=yuv420p")


def venc(fast):
    if fast:
        return ["-c:v", "h264_videotoolbox", "-b:v", "12M", "-pix_fmt", "yuv420p"]
    return ["-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p"]


def render_scene(x, base, W, H, fps, dur, cache, fast, dip):
    f = os.path.join(base, x["file"]) if not os.path.isabs(x["file"]) else x["file"]
    is_vid = f.lower().endswith(VID)
    frames = max(1, round(dur * fps))
    key = json.dumps([os.path.abspath(f), os.path.getmtime(f), W, H, fps, frames, x.get("motion"), x.get("fit"),
                      fast, dip, ZOOM], sort_keys=True)
    out = os.path.join(cache, f"seg{x['n']:03d}_{hashlib.sha1(key.encode()).hexdigest()[:10]}.mp4")
    if os.path.exists(out):
        return out, False
    vf = scene_filter(x, W, H, fps, frames, is_vid)
    if dip:
        d = min(dip, dur / 3)
        vf += f",fade=t=in:st=0:d={d:.3f},fade=t=out:st={max(0, dur - d):.3f}:d={d:.3f}"
    # a still image is one frame: loop it, or a "none"/contain scene comes out 1 frame long
    inp = ["-stream_loop", "-1", "-i", f] if is_vid else (["-loop", "1", "-framerate", str(fps), "-i", f]
                                                          if x.get("motion", "none") == "none" else ["-i", f])
    cmd = [Y.need("ffmpeg"), "-hide_banner", "-loglevel", "error", "-y"] + inp + [
        "-filter_complex", f"[0:v]{vf}[v]", "-map", "[v]", "-frames:v", str(frames), "-r", str(fps), "-an"] + venc(fast) + [out]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        sys.exit(f"scene {x['n']} ({x['file']}) failed:\n{r.stderr.strip()[-600:]}")
    got = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_packets", "-show_entries",
                          "stream=nb_read_packets", "-of", "csv=p=0", out], capture_output=True, text=True).stdout.strip()
    if not got.isdigit() or abs(int(got) - frames) > 1:
        os.remove(out)
        sys.exit(f"scene {x['n']} ({x['file']}): rendered {got} frames, expected {frames}")
    return out, True


def cmd_render(a):
    with open(a.timeline, encoding="utf-8") as fh:
        tl = json.load(fh)
    base = os.path.dirname(os.path.abspath(a.timeline))
    W, H = (int(v) for v in a.size.lower().split("x"))
    audio = Y.probe(a.audio)
    if not audio["has_audio"]:
        sys.exit(f"{a.audio} has no audio")
    total = audio["duration"]
    if not check_timeline(tl, base, total):
        sys.exit("fix the timeline first")
    if os.path.exists(a.output) and not a.force:
        sys.exit(f"{a.output} exists. Use another -o or --force.")
    cache = os.path.join(base, ".assemble_cache")
    os.makedirs(cache, exist_ok=True)
    # scene durations in whole frames, last one absorbs the difference to the narration
    bounds = [round(x["start"] * a.fps) for x in tl] + [round(total * a.fps)]
    segs, made = [], 0
    for i, x in enumerate(tl):
        frames = bounds[i + 1] - bounds[i]
        if frames <= 0:
            continue
        seg, new = render_scene(x, base, W, H, a.fps, frames / a.fps, cache, a.fast, a.dip)
        segs.append(seg)
        made += new
        print(f"  scene {x['n']:>3}/{len(tl)} {frames / a.fps:5.1f}s {x.get('motion', 'none'):<9} "
              f"{'rendered' if new else 'cached'}", flush=True)
    lst = os.path.join(cache, "concat.txt")
    with open(lst, "w") as fh:
        fh.writelines(f"file '{os.path.abspath(s)}'\n" for s in segs)
    silent = os.path.join(cache, "video_only.mp4")
    r = subprocess.run([Y.need("ffmpeg"), "-hide_banner", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0",
                        "-i", lst, "-c", "copy", silent], capture_output=True, text=True)
    if r.returncode:
        sys.exit("joining scenes failed:\n" + r.stderr[-400:])

    # audio: narration (+ ducked music), loudness -14 LUFS
    inputs = ["-i", silent, "-i", a.audio]
    if a.music:
        inputs += ["-stream_loop", "-1", "-i", a.music]
        fade = min(2.0, total / 4)
        graph = (f"[1:a]aresample=48000,aformat=channel_layouts=stereo,asplit=2[voice][key];"
                 f"[2:a]aresample=48000,aformat=channel_layouts=stereo,volume={a.music_volume},atrim=0:{total:.3f},"
                 f"afade=t=in:d=1.5,afade=t=out:st={total - fade:.3f}:d={fade:.3f}[m];"
                 f"[m][key]sidechaincompress=threshold=0.03:ratio=8:attack=20:release=400[ducked];"
                 f"[voice][ducked]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-14:TP=-1:LRA=11[a]")
    else:
        graph = "[1:a]aresample=48000,aformat=channel_layouts=stereo,loudnorm=I=-14:TP=-1:LRA=11[a]"
    sub_in, sub_map = [], []
    if a.subs:
        if a.burn:
            if not Y.ffmpeg_has_filter("subtitles"):
                sys.exit("This ffmpeg has no libass, so subtitles cannot be burned in. Use a soft track (drop --burn) "
                         "and upload the .srt as captions, or install ffmpeg with libass (see yt-video).")
        else:
            sub_in = ["-i", a.subs]
            n_in = 3 if a.music else 2
            sub_map = ["-map", f"{n_in}:0", "-c:s", "mov_text", "-metadata:s:s:0", f"language={a.sub_lang}"]
    vcodec = ["-c:v", "copy"]
    vfilter = []
    if a.subs and a.burn:
        path = a.subs.replace("\\", "\\\\").replace(":", "\\:").replace("'", "\\'")
        vfilter = ["-vf", f"subtitles='{path}'"]
        vcodec = venc(a.fast)
    cmd = ([Y.need("ffmpeg"), "-hide_banner", "-loglevel", "error", "-y"] + inputs + sub_in +
           ["-filter_complex", graph, "-map", "0:v", "-map", "[a]"] + sub_map + vfilter + vcodec +
           ["-c:a", "aac", "-b:a", "192k", "-t", f"{total:.3f}", "-movflags", "+faststart", a.output])
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        sys.exit("final mix failed:\n" + r.stderr[-600:])
    info = Y.probe(a.output)
    vdur = float(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=duration",
                                 "-of", "csv=p=0", a.output], capture_output=True, text=True).stdout.strip() or 0)
    if abs(vdur - total) > 0.5:
        sys.exit(f"{a.output}: picture is {vdur:.1f}s but narration is {total:.1f}s - do not publish; report this")
    print(f"Wrote {a.output}  [{info['width']}x{info['height']} {a.fps}fps, {info['duration']:.1f}s, "
          f"{os.path.getsize(a.output) / 1e6:.1f} MB; {made} scene(s) rendered, {len(segs) - made} from cache]")
    print("  Watch it through once: check every image matches what is being said at that moment.")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("plan"); s.add_argument("--srt", required=True, help="timed narration (yt-transcribe)")
    s.add_argument("--scenes", required=True, help="folder of images/clips in scene order, or one file")
    s.add_argument("--duration", type=float, help="narration length if longer than the last cue")
    s.add_argument("-o", "--output", default="timeline.json"); s.add_argument("--force", action="store_true")
    s.set_defaults(fn=cmd_plan)
    s = sub.add_parser("check"); s.add_argument("timeline"); s.add_argument("--audio"); s.set_defaults(fn=cmd_check)
    s = sub.add_parser("render"); s.add_argument("timeline"); s.add_argument("--audio", required=True)
    s.add_argument("--music"); s.add_argument("--music-volume", type=float, default=0.12)
    s.add_argument("--subs", help=".srt to attach"); s.add_argument("--sub-lang", default="vie")
    s.add_argument("--burn", action="store_true", help="burn subtitles into the picture (needs libass)")
    s.add_argument("--size", default="1920x1080"); s.add_argument("--fps", type=int, default=30)
    s.add_argument("--dip", type=float, default=0.0, help="seconds of fade through black at each cut (0 = hard cut)")
    s.add_argument("--fast", action="store_true", help="hardware encoder (quick drafts)")
    s.add_argument("-o", "--output", required=True); s.add_argument("--force", action="store_true")
    s.set_defaults(fn=cmd_render)
    a = p.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
