#!/usr/bin/env python3
"""video.py - the everyday ffmpeg edits for a YouTube video, one subcommand each.

    python3 video.py info raw.mp4 intro.mp4
    python3 video.py trim raw.mp4 --keep "00:30-02:15,03:00-04:10"      # keep these spans, joined
    python3 video.py trim raw.mp4 --cut "00:00-00:12,10:05-10:40"       # remove these spans
    python3 video.py concat intro.mp4 main.mp4 outro.mp4 -o final.mp4   # different sizes are fine
    python3 video.py loudnorm final.mp4                                 # -14 LUFS, YouTube's target
    python3 video.py music final.mp4 --track bgm.mp3 --volume 0.12 --duck
    python3 video.py subs final.mp4 --srt final.vi.srt --lang vie       # soft track (or --burn)
    python3 video.py frame final.mp4 --at 01:23 --size 1280x720         # thumbnail candidate

Every command writes a NEW file (default: <name>.<command>.mp4 next to the source) and refuses to
overwrite an existing one unless --force. --dry-run prints the ffmpeg command and does nothing.
--fast uses the macOS hardware encoder (h264_videotoolbox): much quicker, slightly bigger files.

ffmpeg runs with -loglevel error, so a successful run prints one line. Needs ffmpeg + ffprobe.
"""
import argparse, json, os, shlex, shutil, subprocess, sys, tempfile


# ---------------------------------------------------------------- helpers

def need(tool):
    path = shutil.which(tool)
    if not path:
        sys.exit(f"{tool} not found on PATH. macOS: brew install ffmpeg")
    return path


def parse_time(s):
    """'75', '1:15', '01:01:15.5' -> seconds."""
    s = s.strip()
    try:
        parts = [float(p) for p in s.split(":")]
    except ValueError:
        sys.exit(f"bad time: {s!r} (use SS, MM:SS or HH:MM:SS)")
    t = 0.0
    for p in parts:
        t = t * 60 + p
    return t


def parse_spans(text):
    spans = []
    for chunk in text.split(","):
        if not chunk.strip():
            continue
        a, sep, b = chunk.partition("-")
        if not sep:
            sys.exit(f"bad span: {chunk!r} (use START-END, e.g. 00:30-02:15)")
        s, e = parse_time(a), parse_time(b)
        if e <= s:
            sys.exit(f"span ends before it starts: {chunk!r}")
        spans.append((s, e))
    return sorted(spans)


def hms(t):
    t = max(0.0, t)
    h, rem = divmod(t, 3600)
    m, s = divmod(rem, 60)
    return f"{int(h):02d}:{int(m):02d}:{s:05.2f}" if h else f"{int(m):02d}:{s:05.2f}"


def probe(path):
    if not os.path.isfile(path):
        sys.exit(f"no such file: {path}")
    out = subprocess.run(
        [need("ffprobe"), "-v", "error", "-show_entries",
         "stream=codec_type,codec_name,width,height,avg_frame_rate,sample_rate,channels"
         ":format=duration,size,bit_rate", "-of", "json", path],
        capture_output=True, text=True)
    if out.returncode:
        sys.exit(f"ffprobe could not read {path}:\n{out.stderr.strip()}")
    d = json.loads(out.stdout)
    v = next((s for s in d.get("streams", []) if s.get("codec_type") == "video"), None)
    a = next((s for s in d.get("streams", []) if s.get("codec_type") == "audio"), None)
    fps = 0.0
    if v and v.get("avg_frame_rate", "0/0") != "0/0":
        n, _, den = v["avg_frame_rate"].partition("/")
        fps = float(n) / float(den or 1) if float(den or 1) else 0.0
    fmt = d.get("format", {})
    return {
        "path": path,
        "duration": float(fmt.get("duration") or 0),
        "size": int(fmt.get("size") or 0),
        "width": int(v["width"]) if v else 0,
        "height": int(v["height"]) if v else 0,
        "fps": fps,
        "vcodec": v.get("codec_name") if v else None,
        "acodec": a.get("codec_name") if a else None,
        "has_video": bool(v),
        "has_audio": bool(a),
    }


def has_filter(name):
    out = subprocess.run([need("ffmpeg"), "-hide_banner", "-filters"],
                         capture_output=True, text=True).stdout
    return any(line.split()[1:2] == [name] for line in out.splitlines() if line.strip())


def out_path(src, tag, given, ext=None):
    if given:
        return given
    root, src_ext = os.path.splitext(src)
    return f"{root}.{tag}{ext or src_ext or '.mp4'}"


def venc(fast):
    if fast:
        return ["-c:v", "h264_videotoolbox", "-b:v", "10M", "-pix_fmt", "yuv420p"]
    return ["-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p"]


AENC = ["-c:a", "aac", "-b:a", "192k", "-ar", "48000"]
TAIL = ["-movflags", "+faststart"]


def run(args, cmd, out):
    if os.path.exists(out) and not args.force and not args.dry_run:
        sys.exit(f"{out} already exists. Pick another -o, or pass --force to overwrite.")
    full = [need("ffmpeg"), "-hide_banner", "-loglevel", "error", "-nostats",
            "-y" if args.force else "-n"] + cmd + [out]
    if args.dry_run:
        print(" ".join(shlex.quote(c) for c in full))
        return
    r = subprocess.run(full)
    if r.returncode:
        sys.exit(f"ffmpeg failed (exit {r.returncode}). Re-run with --dry-run to see the command.")
    report(out)


def report(path):
    i = probe(path)
    size = f"{i['size'] / 1e6:.1f} MB"
    dims = f"{i['width']}x{i['height']} {i['fps']:.2f}fps" if i["has_video"] else "audio only"
    print(f"Wrote {path}  [{hms(i['duration'])}, {dims}, {size}]")


# ---------------------------------------------------------------- commands

def cmd_info(args):
    for p in args.files:
        i = probe(p)
        if i["has_video"]:
            v = f"{i['width']}x{i['height']} {i['fps']:.2f}fps {i['vcodec']}"
        else:
            v = "no video"
        a = i["acodec"] or "NO AUDIO"
        print(f"{p}: {hms(i['duration'])}  {v}  audio={a}  {i['size'] / 1e6:.1f} MB")


def cmd_trim(args):
    info = probe(args.input)
    dur = info["duration"]
    if bool(args.keep) == bool(args.cut):
        sys.exit("give exactly one of --keep or --cut")
    if args.keep:
        keep = [(s, min(e, dur)) for s, e in parse_spans(args.keep) if s < dur]
    else:
        keep, pos = [], 0.0
        for s, e in parse_spans(args.cut):
            if s > pos:
                keep.append((pos, min(s, dur)))
            pos = max(pos, e)
        if pos < dur:
            keep.append((pos, dur))
    keep = [(s, e) for s, e in keep if e - s > 0.04]
    if not keep:
        sys.exit("nothing left to keep")
    total = sum(e - s for s, e in keep)
    print(f"Keeping {len(keep)} span(s), {hms(total)} of {hms(dur)}: "
          + ", ".join(f"{hms(s)}-{hms(e)}" for s, e in keep))
    out = out_path(args.input, "trim", args.output)

    if args.copy:
        if len(keep) != 1:
            sys.exit("--copy only works with one span (no re-encode means no frame-exact joins)")
        s, e = keep[0]
        print("--copy: cut lands on the nearest keyframe, may be off by up to a few seconds")
        run(args, ["-ss", f"{s:.3f}", "-to", f"{e:.3f}", "-i", args.input, "-c", "copy",
                   "-avoid_negative_ts", "make_zero"] + TAIL, out)
        return

    parts, labels = [], ""
    for n, (s, e) in enumerate(keep):
        parts.append(f"[0:v]trim=start={s:.3f}:end={e:.3f},setpts=PTS-STARTPTS[v{n}]")
        if info["has_audio"]:
            parts.append(f"[0:a]atrim=start={s:.3f}:end={e:.3f},asetpts=PTS-STARTPTS[a{n}]")
            labels += f"[v{n}][a{n}]"
        else:
            labels += f"[v{n}]"
    a_n = 1 if info["has_audio"] else 0
    parts.append(f"{labels}concat=n={len(keep)}:v=1:a={a_n}[v]" + ("[a]" if a_n else ""))
    maps = ["-map", "[v]"] + (["-map", "[a]"] if a_n else [])
    graph = _write_graph(";\n".join(parts))
    run(args, ["-i", args.input, "-/filter_complex", graph] + maps
        + venc(args.fast) + (AENC if a_n else []) + TAIL, out)


def cmd_concat(args):
    infos = [probe(p) for p in args.inputs]
    if len(infos) < 2:
        sys.exit("concat needs at least two files")
    if args.size:
        w, _, h = args.size.lower().partition("x")
        W, H = int(w), int(h)
    else:
        big = max(infos, key=lambda i: i["width"] * i["height"])     # never shrink the main video to match an intro
        W, H = big["width"], big["height"]
    fps = args.fps or (max(i["fps"] for i in infos) or 30)
    W, H = W - W % 2, H - H % 2
    print(f"Output frame {W}x{H} @ {fps:g}fps. Clips with another shape are letterboxed, not stretched.")

    cmd, parts, labels = [], [], ""
    for p in args.inputs:
        cmd += ["-i", p]
    extra = len(args.inputs)
    for n, i in enumerate(infos):
        parts.append(f"[{n}:v]scale={W}:{H}:force_original_aspect_ratio=decrease,"
                     f"pad={W}:{H}:(ow-iw)/2:(oh-ih)/2:color=black,setsar=1,fps={fps:g},"
                     f"format=yuv420p[v{n}]")
        if i["has_audio"]:
            parts.append(f"[{n}:a]aresample=48000,aformat=channel_layouts=stereo[a{n}]")
        else:
            print(f"  {i['path']} has no audio: filling with silence")
            cmd += ["-f", "lavfi", "-t", f"{i['duration']:.3f}", "-i",
                    "anullsrc=r=48000:cl=stereo"]
            parts.append(f"[{extra}:a]anull[a{n}]")
            extra += 1
        labels += f"[v{n}][a{n}]"
    parts.append(f"{labels}concat=n={len(infos)}:v=1:a=1[v][a]")
    graph = _write_graph(";\n".join(parts))
    run(args, cmd + ["-/filter_complex", graph, "-map", "[v]", "-map", "[a]"]
        + venc(args.fast) + AENC + TAIL, out_path(args.inputs[0], "concat", args.output))


def cmd_loudnorm(args):
    info = probe(args.input)
    if not info["has_audio"]:
        sys.exit("no audio track to normalise")
    out = out_path(args.input, "loud", args.output)
    af = f"loudnorm=I={args.target}:TP=-1.0:LRA=11"
    run(args, ["-i", args.input, "-map", "0:v?", "-map", "0:a:0", "-c:v", "copy",
               "-af", af] + AENC + TAIL, out)


def cmd_music(args):
    info = probe(args.input)
    if not os.path.isfile(args.track):
        sys.exit(f"no such file: {args.track}")
    dur = info["duration"]
    fade = min(args.fade_out, dur / 2)
    music = (f"[1:a]aresample=48000,aformat=channel_layouts=stereo,volume={args.volume},"
             f"atrim=0:{dur:.3f},afade=t=in:d=1,afade=t=out:st={dur - fade:.3f}:d={fade:.3f}[m]")
    if not info["has_audio"]:
        graph = music.replace("[m]", "[a]")
    elif args.duck:
        graph = (music + ";\n[0:a]aresample=48000,aformat=channel_layouts=stereo,asplit=2[voice][key];\n"
                 "[m][key]sidechaincompress=threshold=0.03:ratio=8:attack=20:release=400[ducked];\n"
                 "[voice][ducked]amix=inputs=2:duration=first:normalize=0[a]")
    else:
        graph = (music + ";\n[0:a]aresample=48000,aformat=channel_layouts=stereo[voice];\n"
                 "[voice][m]amix=inputs=2:duration=first:normalize=0[a]")
    out = out_path(args.input, "music", args.output)
    run(args, ["-i", args.input, "-stream_loop", "-1", "-i", args.track,
               "-/filter_complex", _write_graph(graph),
               "-map", "0:v?", "-map", "[a]", "-c:v", "copy"] + AENC + ["-shortest"] + TAIL, out)


def cmd_subs(args):
    if not os.path.isfile(args.srt):
        sys.exit(f"no such file: {args.srt}")
    probe(args.input)
    if args.burn:
        if not has_filter("subtitles"):
            sys.exit("This ffmpeg was built without libass, so it cannot burn subtitles into the picture.\n"
                     "Options: (1) drop --burn and get a soft subtitle track, (2) upload the .srt to\n"
                     "YouTube as captions (yt-upload --captions; best for search), or (3) install an\n"
                     "ffmpeg with libass: brew tap homebrew-ffmpeg/ffmpeg && "
                     "brew install homebrew-ffmpeg/ffmpeg/ffmpeg")
        out = out_path(args.input, "subbed", args.output)
        path = args.srt.replace("\\", "\\\\").replace(":", "\\:").replace("'", "\\'")
        style = f":force_style='FontSize={args.font_size},Outline=2'" if args.font_size else ""
        run(args, ["-i", args.input, "-vf", f"subtitles='{path}'{style}", "-c:a", "copy"]
            + venc(args.fast) + TAIL, out)
        return
    out = out_path(args.input, "subs", args.output, ".mp4")
    run(args, ["-i", args.input, "-i", args.srt, "-map", "0:v?", "-map", "0:a?", "-map", "1:0",
               "-c:v", "copy", "-c:a", "copy", "-c:s", "mov_text",
               "-metadata:s:s:0", f"language={args.lang}"] + TAIL, out)
    print("Soft subtitle track: players can turn it on/off. YouTube ignores tracks inside the file;"
          " upload the .srt as captions for YouTube.")


def cmd_frame(args):
    info = probe(args.input)
    t = parse_time(args.at)
    if t > info["duration"]:
        sys.exit(f"--at {args.at} is past the end ({hms(info['duration'])})")
    out = out_path(args.input, f"frame-{int(t)}s", args.output, ".jpg")
    vf = []
    if args.size:
        w, _, h = args.size.lower().partition("x")
        vf = ["-vf", f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h}"]
    run(args, ["-ss", f"{t:.3f}", "-i", args.input, "-frames:v", "1", "-q:v", "2"] + vf, out)


_tmp = []


def _write_graph(text):
    """Long filter graphs go in a file: no shell quoting trouble, no argv length limit."""
    f = tempfile.NamedTemporaryFile("w", suffix=".ffgraph", delete=False)
    f.write(text)
    f.close()
    _tmp.append(f.name)
    return f.name


# ---------------------------------------------------------------- cli

def main():
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("-o", "--output", help="output path (default: next to the input)")
    common.add_argument("--force", action="store_true", help="overwrite the output if it exists")
    common.add_argument("--dry-run", action="store_true", help="print the ffmpeg command only")
    common.add_argument("--fast", action="store_true", help="hardware encoder (h264_videotoolbox)")

    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("info", help="duration, size, fps, codecs")
    s.add_argument("files", nargs="+")
    s.set_defaults(fn=cmd_info)

    s = sub.add_parser("trim", parents=[common], help="keep or cut time spans")
    s.add_argument("input")
    s.add_argument("--keep", help='spans to keep, e.g. "00:30-02:15,03:00-04:10"')
    s.add_argument("--cut", help='spans to remove, e.g. "00:00-00:12"')
    s.add_argument("--copy", action="store_true", help="no re-encode (fast, keyframe-accurate only)")
    s.set_defaults(fn=cmd_trim)

    s = sub.add_parser("concat", parents=[common], help="join clips end to end")
    s.add_argument("inputs", nargs="+")
    s.add_argument("--size", help="output WxH (default: the largest clip's)")
    s.add_argument("--fps", type=float, help="output fps (default: the highest clip fps)")
    s.set_defaults(fn=cmd_concat)

    s = sub.add_parser("loudnorm", parents=[common], help="normalise loudness (default -14 LUFS)")
    s.add_argument("input")
    s.add_argument("--target", type=float, default=-14.0, help="integrated LUFS (default -14)")
    s.set_defaults(fn=cmd_loudnorm)

    s = sub.add_parser("music", parents=[common], help="add looping background music")
    s.add_argument("input")
    s.add_argument("--track", required=True, help="music file (you must hold the rights)")
    s.add_argument("--volume", type=float, default=0.12, help="music gain, 0-1 (default 0.12)")
    s.add_argument("--duck", action="store_true", help="dip the music while someone speaks")
    s.add_argument("--fade-out", type=float, default=2.0, help="seconds of fade at the end")
    s.set_defaults(fn=cmd_music)

    s = sub.add_parser("subs", parents=[common], help="attach (or --burn) an .srt")
    s.add_argument("input")
    s.add_argument("--srt", required=True)
    s.add_argument("--lang", default="vie", help="ISO 639-2 code for the soft track (vie, eng)")
    s.add_argument("--burn", action="store_true", help="draw into the picture (needs libass)")
    s.add_argument("--font-size", type=int, help="burned subtitle font size")
    s.set_defaults(fn=cmd_subs)

    s = sub.add_parser("frame", parents=[common], help="grab one frame as a jpg")
    s.add_argument("input")
    s.add_argument("--at", required=True, help="timestamp, e.g. 01:23")
    s.add_argument("--size", help="crop-fill to WxH, e.g. 1280x720 for a thumbnail")
    s.set_defaults(fn=cmd_frame)

    args = p.parse_args()
    if args.cmd != "info":
        need("ffmpeg")
    try:
        args.fn(args)
    finally:
        for f in _tmp:
            try:
                os.unlink(f)
            except OSError:
                pass


if __name__ == "__main__":
    main()
