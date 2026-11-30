#!/usr/bin/env python3
"""apply_edl.py - apply the cuts from deadair.py to the actual video with ffmpeg.

    python3 deadair.py transcript.srt --json > cuts.json
    python3 apply_edl.py video.mp4 cuts.json                    # writes video.cut.mp4
    python3 apply_edl.py video.mp4 cuts.json -o tight.mp4 --dry-run
    python3 apply_edl.py video.mp4 cuts.json --kinds DEAD,FILLER   # leave REPEAT cuts for a human

deadair.py only PRINTS the list. This is the step that applies it, as one re-encode pass, so the
cuts land on the exact frame instead of the nearest keyframe. The original file is never touched.

Needs ffmpeg and ffprobe on PATH. Re-encodes with libx264 + aac (or h264_videotoolbox on macOS with
--fast). Variable-frame-rate phone footage is normalised to a constant frame rate on the way out, so
audio and picture stay in sync after the gaps are closed.

Always watch the result. A cut that is right on paper can still clip a breath or a word the
transcript did not time precisely, and REPEAT cuts in particular are a judgement call.
"""
import json, os, shutil, subprocess, sys


def need(tool):
    path = shutil.which(tool)
    if not path:
        sys.exit(f"{tool} not found on PATH. macOS: brew install ffmpeg")
    return path


def probe(video):
    out = subprocess.run(
        [need("ffprobe"), "-v", "error", "-select_streams", "v:0", "-show_entries",
         "stream=r_frame_rate,avg_frame_rate:format=duration", "-of", "json", video],
        capture_output=True, text=True)
    if out.returncode:
        sys.exit("ffprobe could not read the video:\n" + out.stderr.strip())
    d = json.loads(out.stdout)
    st = (d.get("streams") or [{}])[0]
    fps = st.get("avg_frame_rate") or st.get("r_frame_rate") or "30/1"
    num, _, den = fps.partition("/")
    fps_val = float(num) / float(den or 1) if float(den or 1) else 30.0
    has_audio = bool(subprocess.run(
        [need("ffprobe"), "-v", "error", "-select_streams", "a", "-show_entries", "stream=index",
         "-of", "csv=p=0", video], capture_output=True, text=True).stdout.strip())
    return float(d["format"]["duration"]), (fps_val if fps_val > 0 else 30.0), has_audio


def keep_segments(cuts, duration):
    """Merge overlapping cuts, clamp to the file, and return the spans to KEEP."""
    spans = sorted((max(0.0, c["start"]), min(duration, c["end"])) for c in cuts if c["end"] > c["start"])
    merged = []
    for s, e in spans:
        if e <= s:
            continue
        if merged and s <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], e)
        else:
            merged.append([s, e])
    keep, pos = [], 0.0
    for s, e in merged:
        if s - pos > 0.04:
            keep.append((pos, s))
        pos = max(pos, e)
    if duration - pos > 0.04:
        keep.append((pos, duration))
    return keep, merged


def build_filter(keep, fps, has_audio):
    expr = "+".join(f"between(t,{a:.3f},{b:.3f})" for a, b in keep)
    graph = [f"[0:v]select='{expr}',setpts=N/FRAME_RATE/TB,fps={fps:.3f}[v]"]
    if has_audio:
        graph.append(f"[0:a]aselect='{expr}',asetpts=N/SR/TB[a]")
    return ";\n".join(graph)


def main():
    a = sys.argv[1:]
    if len(a) < 2 or a[0] in ("-h", "--help"):
        print(__doc__); sys.exit(1 if len(a) < 2 else 0)
    dry = "--dry-run" in a
    fast = "--fast" in a
    kinds = None
    if "--kinds" in a:
        kinds = {k.strip().upper() for k in a[a.index("--kinds") + 1].split(",")}
    out = a[a.index("-o") + 1] if "-o" in a else None
    crf = a[a.index("--crf") + 1] if "--crf" in a else "20"
    value_flags = {"-o", "--crf", "--kinds"}
    pos = [x for i, x in enumerate(a) if not x.startswith("-") and (i == 0 or a[i - 1] not in value_flags)]
    if len(pos) < 2:
        print(__doc__); sys.exit(1)
    video, cuts_file = pos[0], pos[1]
    if not os.path.exists(video): sys.exit(f"no such video: {video}")
    if not os.path.exists(cuts_file): sys.exit(f"no such cuts file: {cuts_file}")
    data = json.load(open(cuts_file, encoding="utf-8-sig"))
    cuts = data["cuts"] if isinstance(data, dict) else data
    if kinds:
        cuts = [c for c in cuts if c.get("kind", "").upper() in kinds]
    out = out or os.path.splitext(video)[0] + ".cut.mp4"
    if os.path.abspath(out) == os.path.abspath(video): sys.exit("refusing to overwrite the source video")

    duration, fps, has_audio = probe(video)
    keep, merged = keep_segments(cuts, duration)
    removed = sum(e - s for s, e in merged)
    final = sum(e - s for s, e in keep)
    print(f"  {video}: {duration:.2f}s, {len(cuts)} cuts -> {len(merged)} after merging")
    print(f"  removes {removed:.2f}s ({removed / duration * 100:.1f}%), result {final:.2f}s, {len(keep)} segments")
    if not keep: sys.exit("every second would be cut - check the cuts file")
    if not merged:
        print("  nothing to cut."); return
    if dry:
        for s, e in keep: print(f"    keep {s:8.2f} -> {e:8.2f}")
        return

    graph = build_filter(keep, fps, has_audio)
    maps = ["-map", "[v]"] + (["-map", "[a]"] if has_audio else [])
    venc = ["-c:v", "h264_videotoolbox", "-b:v", "12M"] if fast else ["-c:v", "libx264", "-preset", "medium", "-crf", crf]
    # The filter goes on the command line (no shell involved) because the script-file option was
    # renamed between ffmpeg versions. Roughly 60 bytes per kept segment, so even a few hundred cuts
    # stay far below the operating system's argument limit.
    if len(graph) > 400_000:
        sys.exit("too many cuts for one pass. Split the video, or cut only DEAD gaps (--kinds DEAD).")
    cmd = [need("ffmpeg"), "-y", "-hide_banner", "-loglevel", "error", "-stats", "-i", video,
           "-filter_complex", graph, *maps, *venc, "-pix_fmt", "yuv420p",
           *(["-c:a", "aac", "-b:a", "160k"] if has_audio else []), "-movflags", "+faststart", out]
    r = subprocess.run(cmd)
    if r.returncode: sys.exit("ffmpeg failed")
    got, _, _ = probe(out)
    drift = abs(got - final)
    print(f"\n  wrote {out}  ({got:.2f}s, expected {final:.2f}s, off by {drift:.2f}s)")
    if drift > 0.5:
        print("  WARNING: length is off by more than half a second - open the file and check the cuts.")


if __name__ == "__main__":
    main()
