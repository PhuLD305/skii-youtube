#!/usr/bin/env python3
"""fetch.py - get transcripts, channel listings and your own video files with yt-dlp. No API key.

    python3 fetch.py transcript URL [--lang vi,en] [--out DIR]     # -> DIR/<id>.<lang>.srt
    python3 fetch.py channel URL [--limit 30] [--out collected.json]  # -> input for yt-viral/swipe.py
    python3 fetch.py download URL [--height 1080] [--out DIR]      # -> DIR/<id>.mp4, your own videos only

The .srt from `transcript` is what yt-chapters, yt-edit, yt-retention and yt-shorts read. It is
rebuilt from YouTube's json3 captions, because the plain auto-caption srt repeats every line two or
three times as it scrolls, and that would make every sentence look like a retake to deadair.py.

yt-dlp is found on PATH, then via `uvx yt-dlp`, then as the python module. Install one:
    brew install yt-dlp        or        pip install yt-dlp

Read, do not scrape: this only touches public pages, never a logged-in session. Download only what
you own or have a licence for. A transcript of someone else's video is for reading and research.
"""
import glob, json, os, re, shutil, subprocess, sys, tempfile


def ytdlp_cmd():
    if shutil.which("yt-dlp"):
        return ["yt-dlp"]
    if shutil.which("uvx"):
        # [default] pulls in certifi; plain `uvx yt-dlp` fails with CERTIFICATE_VERIFY_FAILED on
        # python.org builds of Python, which ship without CA certificates
        return ["uvx", "--from", "yt-dlp[default]", "yt-dlp"]
    try:
        import yt_dlp  # noqa: F401
        return [sys.executable, "-m", "yt_dlp"]
    except ImportError:
        sys.exit("yt-dlp not found. Install it:  brew install yt-dlp   (or: pip install yt-dlp)")


def run(args, capture=False):
    cmd = ytdlp_cmd() + args
    # stderr is always captured so a failure can be explained; stdout stays live for progress.
    r = subprocess.run(cmd, stdout=subprocess.PIPE if capture else None, stderr=subprocess.PIPE, text=True)
    if r.returncode:
        err = [l for l in (r.stderr or "").strip().splitlines() if l.startswith("ERROR")] or \
              (r.stderr or "").strip().splitlines()
        msg = "yt-dlp failed" + (":\n  " + "\n  ".join(l[:300] for l in err[-3:]) if err else f" (exit {r.returncode})")
        if "CERTIFICATE_VERIFY_FAILED" in (r.stderr or ""):
            msg += ("\n  Python cannot find its CA certificates (common with python.org installs). Fix: "
                    "`brew install yt-dlp`, or `pip install 'yt-dlp[default]'` (includes certifi).")
        elif "Sign in to confirm" in (r.stderr or "") or "HTTP Error 429" in (r.stderr or ""):
            msg += "\n  YouTube is rate-limiting or asking for a sign-in. Wait, or try again from another network."
        sys.exit(msg)
    return r.stdout if capture else None


def flag(a, name, default=None):
    return a[a.index(name) + 1] if name in a else default


def ts(sec):
    ms = int(round(sec * 1000))
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def json3_to_srt(path, out):
    """YouTube json3 -> srt. Drops empty/newline-only events and clamps each cue to the next one."""
    events = json.load(open(path, encoding="utf-8")).get("events", [])
    cues = []
    for ev in events:
        segs = ev.get("segs")
        if not segs or "tStartMs" not in ev:
            continue
        text = re.sub(r"\s+", " ", "".join(s.get("utf8", "") for s in segs)).strip()
        if not text or text in ("[Music]", "[Âm nhạc]", "[Nhạc]"):
            continue
        start = ev["tStartMs"] / 1000
        cues.append([start, start + ev.get("dDurationMs", 2000) / 1000, text])
    for i in range(len(cues) - 1):
        cues[i][1] = max(cues[i][0] + 0.2, min(cues[i][1], cues[i + 1][0]))
    with open(out, "w", encoding="utf-8") as f:
        for i, (s, e, t) in enumerate(cues, 1):
            f.write(f"{i}\n{ts(s)} --> {ts(e)}\n{t}\n\n")
    return len(cues)


def cmd_transcript(a, url):
    langs = [x.strip() for x in flag(a, "--lang", "vi,en").split(",") if x.strip()]
    outdir = flag(a, "--out", ".")
    os.makedirs(outdir, exist_ok=True)
    # Exact tracks only: "vi" (or the uploader's own track) and "vi-orig". A wildcard such as "en.*" also
    # matches every machine-translated track (en-de, en-fr, ...) and YouTube answers that with HTTP 429.
    sub_langs = ",".join(f"{l},{l}-orig" for l in langs)
    with tempfile.TemporaryDirectory() as tmp:
        run(["--skip-download", "--write-subs", "--write-auto-subs", "--sub-langs", sub_langs,
             "--sub-format", "json3", "--sleep-subtitles", "1", "--no-playlist", "-o", os.path.join(tmp, "%(id)s"), url])
        files = glob.glob(os.path.join(tmp, "*.json3"))
        if not files:
            sys.exit("no captions for those languages. Check --lang, or transcribe the audio "
                     "(whisper / faster-whisper) and use that srt instead.")

        def rank(p):
            lang = os.path.basename(p).split(".")[-2]
            for i, l in enumerate(langs):
                if lang == l or lang.startswith(l + "-"):
                    return (i, 0 if "orig" not in lang else 1, lang)
            return (len(langs), 0, lang)

        best = sorted(files, key=rank)[0]
        vid = os.path.basename(best).split(".")[0]
        lang = os.path.basename(best).split(".")[-2]
        out = os.path.join(outdir, f"{vid}.{lang}.srt")
        n = json3_to_srt(best, out)
    print(f"  {out}  ({n} cues, {lang})")
    print("  Auto-captions can mis-hear names and numbers. Read it before you quote it.")


def cmd_channel(a, url):
    limit = int(flag(a, "--limit", "30"))
    out = flag(a, "--out", "collected.json")
    if re.search(r"youtube\.com/(@[^/]+|channel/[^/]+|c/[^/]+|user/[^/]+)/?$", url):
        url = url.rstrip("/") + "/videos"
    text = run(["--flat-playlist", "-J", "--playlist-end", str(limit), url], capture=True)
    data = json.loads(text)
    chan = data.get("channel") or data.get("uploader") or data.get("title") or "?"
    rows, no_views = [], 0
    for e in data.get("entries") or []:
        if not e:
            continue
        views = e.get("view_count")
        if views is None:
            no_views += 1
        rows.append({"channel": e.get("channel") or e.get("uploader") or chan, "title": e.get("title", ""),
                     "views": views or 0, "url": e.get("url") or e.get("webpage_url") or "",
                     "duration": e.get("duration") or 0})
    with open(out, "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=1)
    print(f"  {out}  ({len(rows)} videos from {chan})")
    if no_views:
        print(f"  {no_views} video(s) had no view count and are stored as 0; "
              "swipe.py medians will be wrong until they are filled in.")
    if len(rows) < 4:
        print("  swipe.py needs at least 4 videos per channel. Raise --limit.")


def cmd_download(a, url):
    height = flag(a, "--height", "1080")
    outdir = flag(a, "--out", ".")
    os.makedirs(outdir, exist_ok=True)
    fmt = f"bv*[height<={height}][vcodec^=avc1]+ba[ext=m4a]/bv*[height<={height}]+ba/b[height<={height}]/b"
    run(["-f", fmt, "--merge-output-format", "mp4", "--no-playlist",
         "-o", os.path.join(outdir, "%(id)s.%(ext)s"), "--print", "after_move:filepath", url])


def main():
    a = sys.argv[1:]
    if len(a) < 2 or a[0] not in ("transcript", "channel", "download"):
        print(__doc__); sys.exit(0 if a and a[0] in ("-h", "--help") else 1)
    value_flags = {"--lang", "--out", "--limit", "--height"}
    pos = [x for i, x in enumerate(a[1:], 1) if not x.startswith("-") and a[i - 1] not in value_flags]
    if not pos:
        print(__doc__); sys.exit(1)
    {"transcript": cmd_transcript, "channel": cmd_channel, "download": cmd_download}[a[0]](a, pos[0])


if __name__ == "__main__":
    main()
