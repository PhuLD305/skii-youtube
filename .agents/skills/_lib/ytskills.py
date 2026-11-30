"""ytskills.py - helpers shared by the tools in .agents/skills/*/ (not a skill itself: no SKILL.md).

    import os, sys
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_lib"))
    import ytskills as Y

    Y.http_get(url)                       # str; urllib, then curl when Python has no CA certificates
    Y.http_get(url, binary=True)          # bytes
    Y.ensure(["matplotlib"], __file__)    # import works, or re-run this script via `uv run --with ...`
    Y.ytdlp()                             # argv prefix for yt-dlp (PATH, uvx with certifi, module)
    Y.need("ffmpeg")                      # absolute path or exit with an install hint
    Y.ffmpeg_has_filter("subtitles")      # bool

One place for the three things that broke more than once: missing CA certificates on python.org
builds of Python, missing optional libraries, and finding yt-dlp.
"""
import importlib, os, shutil, ssl, subprocess, sys, urllib.error, urllib.request

UA = "Mozilla/5.0 (yt-skills)"


def http_get(url, timeout=60, binary=False, headers=None, allow_404=False):
    """GET a URL. Falls back to curl only for SSL certificate errors, so real HTTP errors still
    surface. With allow_404, a 404 returns None instead of raising."""
    h = {"User-Agent": UA}
    h.update(headers or {})
    req = urllib.request.Request(url, headers=h)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            data = r.read()
            return data if binary else data.decode("utf-8")
    except urllib.error.HTTPError as e:
        if allow_404 and e.code == 404:
            return None
        raise
    except urllib.error.URLError as e:
        if not isinstance(getattr(e, "reason", None), ssl.SSLError):
            raise
    cmd = ["curl", "-sL", "--max-time", str(timeout), "-A", h["User-Agent"], "-w", "\n%{http_code}"]
    for k, v in h.items():
        if k != "User-Agent":
            cmd += ["-H", f"{k}: {v}"]
    r = subprocess.run(cmd + [url], capture_output=True)
    body, _, code = r.stdout.rpartition(b"\n")
    code = code.decode().strip()
    if code == "404" and allow_404:
        return None
    if r.returncode or not code.startswith("2"):
        raise RuntimeError(f"HTTP {code or 'error'} (curl exit {r.returncode}) for {url}")
    return body if binary else body.decode("utf-8")


def ensure(packages, script, modules=None, python="3.12", env_flag=None):
    """Make sure `modules` import (default: the package names). If not, re-run `script` through
    `uv run --with <packages>` so nothing is installed into the user's Python. Never returns when
    it re-runs; the child's exit code becomes ours."""
    modules = modules or [p.split("[")[0].split("=")[0].replace("-", "_") for p in packages]
    try:
        for m in modules:
            importlib.import_module(m)
        return
    except ImportError:
        pass
    flag = env_flag or ("YT_SKILLS_VIA_UV_" + os.path.basename(script).split(".")[0].upper())
    pip = "pip install " + " ".join(packages)
    if os.environ.get(flag):
        sys.exit(f"{', '.join(packages)} failed to load even inside uv. Install them yourself: {pip}")
    uv = shutil.which("uv")
    if not uv:
        sys.exit(f"Missing: {', '.join(packages)}. Install: {pip}   (or `brew install uv` and this installs them on demand)")
    cmd = [uv, "run", "--quiet", "--no-project", "--python", python]
    for p in packages:
        cmd += ["--with", p]
    cmd += ["python", os.path.abspath(script)] + sys.argv[1:]
    sys.exit(subprocess.call(cmd, env=dict(os.environ, **{flag: "1"})))


def ytdlp():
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
        sys.exit("yt-dlp not found. Install it:  brew install yt-dlp   (or: brew install uv)")


def need(tool, hint=None):
    path = shutil.which(tool)
    if not path:
        sys.exit(f"{tool} not found on PATH. " + (hint or "macOS: brew install ffmpeg"))
    return path


_filters = None


def ffmpeg_has_filter(name):
    global _filters
    if _filters is None:
        out = subprocess.run([need("ffmpeg"), "-hide_banner", "-filters"], capture_output=True, text=True).stdout
        _filters = {l.split()[1] for l in out.splitlines() if len(l.split()) > 2 and l.startswith(" ")}
    return name in _filters


def probe(path):
    """duration (s), width, height, fps, has_audio, has_video for a media file."""
    import json
    if not os.path.isfile(path):
        sys.exit(f"no such file: {path}")
    r = subprocess.run([need("ffprobe"), "-v", "error", "-show_entries",
                        "stream=codec_type,width,height,avg_frame_rate:format=duration", "-of", "json", path],
                       capture_output=True, text=True)
    if r.returncode:
        sys.exit(f"ffprobe could not read {path}")
    d = json.loads(r.stdout)
    v = next((s for s in d.get("streams", []) if s.get("codec_type") == "video"), None)
    a = next((s for s in d.get("streams", []) if s.get("codec_type") == "audio"), None)
    fps = 0.0
    if v and v.get("avg_frame_rate", "0/0") not in ("0/0", ""):
        n_, _, d_ = v["avg_frame_rate"].partition("/")
        fps = float(n_) / float(d_ or 1) if float(d_ or 1) else 0.0
    return {"duration": float(d.get("format", {}).get("duration") or 0), "width": int(v["width"]) if v else 0,
            "height": int(v["height"]) if v else 0, "fps": fps, "has_audio": bool(a), "has_video": bool(v)}
