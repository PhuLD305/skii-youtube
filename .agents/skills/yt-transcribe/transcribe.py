#!/usr/bin/env python3
"""transcribe.py - a timed .srt from your own video or audio, on this machine, with Whisper.

    python3 transcribe.py raw.mp4                         # -> raw.vi.srt next to the video
    python3 transcribe.py raw.mp4 --lang en --model small
    python3 transcribe.py raw.mp4 --json                  # also raw.vi.json (deadair/chapters read it)
    python3 transcribe.py raw.mp4 --prompt "Kiro, Golang, goroutine"   # spell names right

Backends, first one found wins (or force one with --backend):
  mlx      mlx-whisper     Apple Silicon GPU, fastest on a Mac
  faster   faster-whisper  CPU / CUDA, good anywhere
  openai   openai-whisper  the original, slowest
If none is installed and `uv` is on PATH, the script re-runs itself through `uv run --with ...`, which
installs the backend into uv's cache, not into your Python. The first run also downloads the model
(turbo ~1.6 GB, small ~0.5 GB) into ~/.cache/huggingface.

Cues are rebuilt from word timings: a new cue starts at every pause longer than --gap, so silences
fall BETWEEN cues. That is what yt-edit/deadair.py needs to find dead air, and it gives captions of a
readable length. Known Whisper hallucinations on silence are removed and reported.
"""
import argparse, json, os, platform, re, shutil, subprocess, sys, tempfile, time

# Model downloads print a progress bar per file; keep the output to the lines that matter.
os.environ.setdefault("HF_HUB_DISABLE_PROGRESS_BARS", "1")
os.environ.setdefault("HF_HUB_VERBOSITY", "error")
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")

MODELS = {
    "mlx": {"tiny": "mlx-community/whisper-tiny", "base": "mlx-community/whisper-base-mlx",
            "small": "mlx-community/whisper-small-mlx", "medium": "mlx-community/whisper-medium-mlx",
            "large": "mlx-community/whisper-large-v3-mlx", "turbo": "mlx-community/whisper-large-v3-turbo"},
    "faster": {"tiny": "tiny", "base": "base", "small": "small", "medium": "medium",
               "large": "large-v3", "turbo": "large-v3-turbo"},
    "openai": {"tiny": "tiny", "base": "base", "small": "small", "medium": "medium",
               "large": "large-v3", "turbo": "turbo"},
}
PACKAGES = {"mlx": "mlx-whisper", "faster": "faster-whisper", "openai": "openai-whisper"}
MODULES = {"mlx": "mlx_whisper", "faster": "faster_whisper", "openai": "whisper"}

# Text Whisper invents over silence or music. HARD ones come from the subtitle credits it was
# trained on and are never real speech in your video, so they are dropped. SOFT ones can be real
# (you may well say "đăng ký kênh"), so they are only reported with their timecode.
HARD = ["ghiền mì gõ", "amara.org", "subtitles by", "la la school", "subtitle by",
        "sous-titres", "untertitel", "字幕"]
SOFT = ["subscribe", "đăng ký kênh", "cảm ơn các bạn đã theo dõi", "cảm ơn các bạn đã xem",
        "hẹn gặp lại các bạn", "thanks for watching", "thank you for watching"]


def need(tool):
    path = shutil.which(tool)
    if not path:
        sys.exit(f"{tool} not found on PATH. macOS: brew install ffmpeg")
    return path


def installed(backend):
    try:
        __import__(MODULES[backend])
        return True
    except Exception:
        return False


def default_backend():
    apple = sys.platform == "darwin" and platform.machine() == "arm64"
    return "mlx" if apple else "faster"


def pick_backend(forced):
    if forced:
        if installed(forced):
            return forced
        return reexec_with_uv(forced)
    for b in ("mlx", "faster", "openai"):
        if b == "mlx" and default_backend() != "mlx":
            continue
        if installed(b):
            return b
    return reexec_with_uv(default_backend())


def reexec_with_uv(backend):
    pkg = PACKAGES[backend]
    if os.environ.get("YT_TRANSCRIBE_VIA_UV"):
        sys.exit(f"{pkg} failed to load even inside uv. Install it yourself: pip install {pkg}")
    uv = shutil.which("uv")
    if not uv:
        sys.exit(f"No Whisper backend installed. Install one:\n  pip install {pkg}\n"
                 "(or install uv - brew install uv - and this script installs it on demand)")
    print(f"{pkg} not installed here; running through uv (first time installs it, ~1 min)", flush=True)
    env = dict(os.environ, YT_TRANSCRIBE_VIA_UV="1")
    cmd = [uv, "run", "--quiet", "--no-project", "--python", "3.12", "--with", pkg,
           "python", os.path.abspath(__file__)] + sys.argv[1:]
    if "--backend" not in sys.argv:
        cmd += ["--backend", backend]
    sys.exit(subprocess.call(cmd, env=env))


def extract_audio(src, dst):
    r = subprocess.run([need("ffmpeg"), "-nostdin", "-hide_banner", "-loglevel", "error", "-y",
                        "-i", src, "-vn", "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", dst])
    if r.returncode or not os.path.getsize(dst):
        sys.exit(f"ffmpeg could not read audio from {src} (no audio track?)")
    out = subprocess.run([need("ffprobe"), "-v", "error", "-show_entries", "format=duration",
                          "-of", "csv=p=0", dst], capture_output=True, text=True).stdout.strip()
    return float(out or 0)


# ---------------------------------------------------------------- backends -> common shape
# Every backend returns: language, [ {start, end, text, words: [ {start, end, word} ]} ]

def run_mlx(wav, model, lang, prompt, words):
    import mlx_whisper
    r = mlx_whisper.transcribe(wav, path_or_hf_repo=model, language=lang, initial_prompt=prompt,
                               word_timestamps=words, condition_on_previous_text=False, verbose=None)
    return r.get("language") or lang, r.get("segments", [])


def run_openai(wav, model, lang, prompt, words):
    import whisper
    m = whisper.load_model(model)
    r = m.transcribe(wav, language=lang, initial_prompt=prompt, word_timestamps=words,
                     condition_on_previous_text=False, fp16=False, verbose=None)
    return r.get("language") or lang, r.get("segments", [])


def run_faster(wav, model, lang, prompt, words):
    from faster_whisper import WhisperModel
    m = WhisperModel(model, device="auto", compute_type="auto")
    segs, info = m.transcribe(wav, language=lang, initial_prompt=prompt, word_timestamps=words,
                              condition_on_previous_text=False, vad_filter=True)
    out = []
    for s in segs:
        out.append({"start": s.start, "end": s.end, "text": s.text,
                    "words": [{"start": w.start, "end": w.end, "word": w.word} for w in (s.words or [])]})
    return info.language or lang, out


RUN = {"mlx": run_mlx, "faster": run_faster, "openai": run_openai}


# ---------------------------------------------------------------- cues

def build_cues(segments, gap, max_dur, max_chars):
    cues = []
    for seg in segments:
        words = [w for w in (seg.get("words") or []) if str(w.get("word", "")).strip()]
        if not words:
            text = seg.get("text", "").strip()
            if text:
                cues.append([float(seg["start"]), float(seg["end"]), text])
            continue
        cur = None
        for w in words:
            ws, we = float(w["start"]), max(float(w["end"]), float(w["start"]))
            tok = str(w["word"])
            if cur:
                text = cur[2]
                split = (ws - cur[1] > gap
                         or we - cur[0] > max_dur
                         or len(text) + len(tok) > max_chars
                         or (re.search(r"[.?!…]$", text) and len(text) >= 15))
                if split:
                    cues.append(cur)
                    cur = None
            if cur is None:
                cur = [ws, we, tok.strip()]
            else:
                cur[1] = we
                cur[2] = cur[2] + (tok if tok[:1].isspace() else " " + tok)
        if cur:
            cues.append(cur)
    for c in cues:
        c[2] = re.sub(r"\s+", " ", c[2]).strip()
    cues = [c for c in cues if c[2]]
    cues.sort(key=lambda c: c[0])
    for a, b in zip(cues, cues[1:]):            # no overlaps; short words get a readable minimum
        a[1] = min(max(a[1], a[0] + 0.3), b[0])
    if cues:
        cues[-1][1] = max(cues[-1][1], cues[-1][0] + 0.3)
    return cues


def clean(cues):
    """Drop HARD hallucinations. Everything else is only REPORTED: deleting a line the speaker really
    said is worse than leaving one Whisper made up, and a human can tell them apart by listening."""
    kept, notes = [], []
    for c in cues:
        low = c[2].lower()
        if any(h in low for h in HARD):
            notes.append(f"removed {ts(c[0])} (Whisper hallucination): {c[2][:60]}")
            continue
        if any(s in low for s in SOFT):
            notes.append(f"check   {ts(c[0])} (often hallucinated, keep if you said it): {c[2][:60]}")
        kept.append(c)
    i = 0
    while i < len(kept):                         # 3+ identical lines in a row: likely a Whisper loop
        norm = re.sub(r"\W+", "", kept[i][2].lower())
        j = i
        while j + 1 < len(kept) and norm and re.sub(r"\W+", "", kept[j + 1][2].lower()) == norm:
            j += 1
        if j - i >= 2:
            notes.append(f"check   {ts(kept[i][0])}-{ts(kept[j][1])} ({j - i + 1} identical lines, "
                         f"Whisper loop or real repetition): {kept[i][2][:50]}")
        i = j + 1
    return kept, notes


def ts(t, srt=False):
    ms = int(round(t * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}" if srt else (f"{h}:{m:02d}:{s:02d}" if h else f"{m:02d}:{s:02d}")


def write_srt(cues, path):
    with open(path, "w", encoding="utf-8") as f:
        for i, (s, e, t) in enumerate(cues, 1):
            f.write(f"{i}\n{ts(s, True)} --> {ts(e, True)}\n{t}\n\n")


# ---------------------------------------------------------------- main

def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("input", help="video or audio file")
    p.add_argument("--lang", default="vi", help="spoken language: vi, en, ja ... or 'auto' (default vi)")
    p.add_argument("--model", default="turbo",
                   help="tiny/base/small/medium/large/turbo, or a full model id (default turbo)")
    p.add_argument("--backend", choices=list(RUN), help="force a backend")
    p.add_argument("--prompt", help="names and terms to spell right, e.g. 'Kiro, Golang'")
    p.add_argument("--out", help="output folder (default: next to the input)")
    p.add_argument("--json", action="store_true", help="also write <name>.<lang>.json")
    p.add_argument("--gap", type=float, default=0.5, help="pause (s) that starts a new cue (default 0.5)")
    p.add_argument("--max-dur", type=float, default=6.0, help="longest cue in seconds (default 6)")
    p.add_argument("--max-chars", type=int, default=84, help="longest cue in characters (default 84)")
    p.add_argument("--no-words", action="store_true", help="skip word timings (faster, coarser cues)")
    p.add_argument("--force", action="store_true", help="overwrite an existing .srt")
    a = p.parse_args()

    if not os.path.isfile(a.input):
        sys.exit(f"no such file: {a.input}")
    lang = None if a.lang == "auto" else a.lang
    stem = os.path.splitext(os.path.basename(a.input))[0]
    outdir = a.out or os.path.dirname(os.path.abspath(a.input))
    if lang:
        srt = os.path.join(outdir, f"{stem}.{lang}.srt")
        if os.path.exists(srt) and not a.force:
            sys.exit(f"{srt} already exists. Use it, or pass --force to redo it.")

    backend = pick_backend(a.backend)
    model = MODELS[backend].get(a.model, a.model)
    os.makedirs(outdir, exist_ok=True)

    with tempfile.TemporaryDirectory() as tmp:
        wav = os.path.join(tmp, "audio.wav")
        dur = extract_audio(a.input, wav)
        print(f"Transcribing {ts(dur)} of audio with {backend} / {model} ...", flush=True)
        t0 = time.time()
        try:
            got_lang, segments = RUN[backend](wav, model, lang, a.prompt, not a.no_words)
        except Exception as e:
            sys.exit(f"{backend} failed: {e.__class__.__name__}: {str(e)[:300]}")
        took = time.time() - t0

    lang = lang or got_lang or "und"
    srt = os.path.join(outdir, f"{stem}.{lang}.srt")
    if os.path.exists(srt) and not a.force:
        sys.exit(f"{srt} already exists. Use it, or pass --force to redo it.")
    cues, notes = clean(build_cues(segments, a.gap, a.max_dur, a.max_chars))
    if not cues:
        sys.exit("Whisper heard no speech. Wrong --lang, or the audio track is silent/music only.")
    write_srt(cues, srt)
    speech = sum(e - s for s, e, _ in cues)
    print(f"Wrote {srt}  [{len(cues)} cues, {ts(speech)} of speech in {ts(dur)}, "
          f"{took:.0f}s, {dur / max(took, 0.1):.1f}x realtime]")
    if a.json:
        js = os.path.join(outdir, f"{stem}.{lang}.json")
        with open(js, "w", encoding="utf-8") as f:
            json.dump({"source": a.input, "language": lang, "duration": dur, "model": model,
                       "segments": [{"start": round(s, 3), "end": round(e, 3), "text": t} for s, e, t in cues]},
                      f, ensure_ascii=False, indent=1)
        print(f"Wrote {js}")
    for n in notes[:12]:
        print("  " + n)
    if len(notes) > 12:
        print(f"  ... and {len(notes) - 12} more")
    print("Whisper mis-hears names, numbers and brand words. Read the lines you will quote or cut on.")


if __name__ == "__main__":
    main()
