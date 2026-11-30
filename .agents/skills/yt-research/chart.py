#!/usr/bin/env python3
"""chart.py - video-ready charts (1920x1080 PNG, or an animated MP4) from a CSV, with the source
printed on the chart.

    python3 chart.py line gdp.csv --title "GDP bình quân đầu người" --unit "USD" \
        --source "World Bank WDI (NY.GDP.PCAP.CD)" --highlight "Việt Nam"
    python3 chart.py line gdp.csv ... --animate 6            # 6 s line draw -> gdp.mp4
    python3 chart.py bar exports.csv --title "..." --source "..."
    python3 chart.py hbar ranking.csv --title "..." --source "..." --top 10
    python3 chart.py line gdp.csv ... --size 1080x1920        # vertical, for Shorts

CSV: header row; first column is x (year or category); every other column is one series. Empty
cells are gaps. econ.py writes exactly this shape.

--source is required: a chart without a source is a claim without a source.
Bars always start at zero (a cut bar axis is the classic misleading chart). Line charts may start
elsewhere, but the axis is labelled so the cut is visible. Numbers use Vietnamese formatting by
default (1.234,5); --locale en for 1,234.5.

Needs matplotlib. If it is not installed and `uv` is on PATH, the script re-runs itself through
`uv run --with matplotlib` (installed into uv's cache, not your Python). --animate needs ffmpeg.
"""
import argparse, csv, math, os, shutil, subprocess, sys

def ensure_matplotlib():
    try:
        import matplotlib  # noqa: F401
        return
    except ImportError:
        pass
    if os.environ.get("YT_CHART_VIA_UV") or not shutil.which("uv"):
        sys.exit("matplotlib missing. Install it: pip install matplotlib  (or brew install uv)")
    env = dict(os.environ, YT_CHART_VIA_UV="1")
    sys.exit(subprocess.call([shutil.which("uv"), "run", "--quiet", "--no-project", "--python", "3.12",
                              "--with", "matplotlib", "python", os.path.abspath(__file__)] + sys.argv[1:],
                             env=env))


THEMES = {
    "dark": {"bg": "#101418", "fg": "#e8eaed", "muted": "#8a939c", "grid": "#2a3138",
             "palette": ["#f2a93b", "#4fb3d9", "#e4572e", "#76b041", "#b07cc6", "#e8e288", "#ff7f9f"],
             "accent": "#f2a93b", "other": "#5f6b75"},
    "light": {"bg": "#ffffff", "fg": "#1b1f23", "muted": "#5f6b75", "grid": "#e3e6e8",
              "palette": ["#d9480f", "#1971c2", "#2b8a3e", "#ae3ec9", "#e8590c", "#0c8599", "#c2255c"],
              "accent": "#d9480f", "other": "#adb5bd"},
}


def read_csv(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        rows = [r for r in csv.reader(f) if r and any(c.strip() for c in r)]
    if len(rows) < 2 or len(rows[0]) < 2:
        sys.exit(f"{path}: need a header row and at least one data row with 2+ columns")
    head, body = rows[0], rows[1:]
    xs = [r[0].strip() for r in body]
    series = {}
    for j, name in enumerate(head[1:], 1):
        vals = []
        for r in body:
            c = (r[j] if j < len(r) else "").strip().replace("\u00a0", "").replace(" ", "")
            if c in ("", "..", "-", "NA", "nan"):
                vals.append(None)
                continue
            if "," in c and "." in c:                      # 1.234,5 or 1,234.5
                c = c.replace(".", "").replace(",", ".") if c.rfind(",") > c.rfind(".") else c.replace(",", "")
            elif "," in c:
                c = c.replace(",", ".") if len(c.split(",")[-1]) != 3 else c.replace(",", "")
            try:
                vals.append(float(c))
            except ValueError:
                sys.exit(f"{path}: cannot read {r[j]!r} in column {name!r} as a number")
        series[name.strip()] = vals
    return head[0].strip(), xs, series


def numeric_x(xs):
    try:
        return [float(x) for x in xs]
    except ValueError:
        return None


def fmt_number(v, locale, decimals=None):
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return ""
    a = abs(v)
    if locale == "vi":
        for lim, word in ((1e12, "nghìn tỷ"), (1e9, "tỷ"), (1e6, "triệu")):
            if a >= lim:
                return _sep(v / lim, locale, 1 if a / lim < 100 else 0) + " " + word
    else:
        for lim, word in ((1e12, "T"), (1e9, "B"), (1e6, "M")):
            if a >= lim:
                return _sep(v / lim, locale, 1 if a / lim < 100 else 0) + word
    if decimals is None:
        decimals = 0 if a >= 100 or float(v).is_integer() else (1 if a >= 10 else 2)
    return _sep(v, locale, decimals)


def _sep(v, locale, d):
    s = f"{v:,.{d}f}"
    if d and set(s.split(".")[-1]) == {"0"}:
        s = s.split(".")[0]
    if locale == "vi":
        s = s.replace(",", "\u2009").replace(".", ",").replace("\u2009", ".")
    return s


def ease(t):
    return 1 - (1 - t) ** 3


def build(a):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import FuncFormatter

    xname, xs, series = read_csv(a.csv)
    th = THEMES[a.theme]
    W, H = (int(v) for v in a.size.lower().split("x"))
    vertical = H > W
    base = min(W, H) / 1080.0
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 22 * base,
                         "axes.edgecolor": th["grid"], "axes.labelcolor": th["muted"],
                         "xtick.color": th["muted"], "ytick.color": th["muted"]})

    if a.kind == "hbar":
        if len(series) != 1:
            sys.exit("hbar takes one value column (category, value)")
        name, vals = next(iter(series.items()))
        pairs = [(x, v) for x, v in zip(xs, vals) if v is not None]
        pairs.sort(key=lambda p: p[1], reverse=not a.ascending)
        if a.top:
            pairs = pairs[: a.top]
        xs, series = [p[0] for p in pairs], {name: [p[1] for p in pairs]}

    names = list(series)
    hl = [h.strip() for h in a.highlight.split(",")] if a.highlight else []
    missing = [h for h in hl if h not in names and h not in xs]
    if missing:
        sys.exit(f"--highlight {missing} not found. Columns: {names}; categories: {xs[:12]}")

    def color(i, name):
        if hl:
            return th["accent"] if name in hl else th["other"]
        return th["palette"][i % len(th["palette"])]

    fig = plt.figure(figsize=(W / 100, H / 100), dpi=100, facecolor=th["bg"])
    top = (0.80 if a.subtitle else 0.84) if not vertical else (0.84 if a.subtitle else 0.87)
    left = 0.08 if not vertical else 0.14
    if a.kind == "hbar":                          # room for the longest category name
        px = max(len(x) for x in xs) * 0.62 * 22 * base * 100 / 72
        left = min(0.45, 0.05 + px / W)
    width = (0.70 if not vertical else 0.56) if a.kind == "line" else 0.92 - left
    ax = fig.add_axes([left, 0.12, width, top - 0.12])
    ax.set_facecolor(th["bg"])
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.grid(True, axis="x" if a.kind == "hbar" else "y", color=th["grid"], linewidth=1.2 * base)
    ax.set_axisbelow(True)
    fig.text(0.05, 0.94 if not vertical else 0.95, a.title, color=th["fg"], fontsize=44 * base,
             fontweight="bold", va="top", wrap=True)
    if a.subtitle:
        fig.text(0.05, 0.875 if not vertical else 0.905, a.subtitle, color=th["muted"], fontsize=26 * base, va="top")
    fig.text(0.05, 0.035, f"Nguồn: {a.source}" if a.locale == "vi" else f"Source: {a.source}",
             color=th["muted"], fontsize=18 * base)
    if a.note:
        fig.text(0.95, 0.035, a.note, color=th["muted"], fontsize=18 * base, ha="right")
    yfmt = FuncFormatter(lambda v, _: fmt_number(v, a.locale))
    from matplotlib.ticker import MaxNLocator
    ax.yaxis.set_major_locator(MaxNLocator(6))
    unit = f" ({a.unit})" if a.unit else ""

    allv = [v for vs in series.values() for v in vs if v is not None]
    if not allv:
        sys.exit("no numbers in the CSV")
    if a.log and min(allv) <= 0:
        sys.exit("--log needs all values > 0")

    artists = {}
    if a.kind == "line":
        xn = numeric_x(xs)
        xv = xn if xn else list(range(len(xs)))
        lo, hi = (min(allv), max(allv))
        if a.zero:
            lo = min(0, lo)
        pad = (hi - lo) * 0.08 or abs(hi) * 0.1 or 1
        if a.log:
            ax.set_yscale("log")
            ax.set_ylim(lo / 1.3, hi * 1.3)
        else:
            bottom = lo - pad
            if lo >= 0 and bottom < 0:
                bottom = 0                       # positive data: no empty band below zero
            ax.set_ylim(bottom, hi + pad)
        ax.set_xlim(xv[0], xv[-1])
        if not xn:
            ax.set_xticks(xv)
            ax.set_xticklabels(xs, rotation=0)
        else:
            ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{int(v)}" if float(v).is_integer() else ""))
        ax.yaxis.set_major_formatter(yfmt)
        if a.unit:
            ax.set_ylabel(a.unit, fontsize=20 * base)
        order = sorted(range(len(names)), key=lambda i: names[i] in hl)  # highlighted drawn last
        for i in order:
            n = names[i]
            lw = (6 if n in hl or not hl else 3.5) * base
            line, = ax.plot([], [], color=color(i, n), linewidth=lw, solid_capstyle="round")
            dot, = ax.plot([], [], "o", color=color(i, n), markersize=12 * base)
            lab = ax.text(0, 0, "", color=color(i, n), fontsize=22 * base, fontweight="bold" if n in hl else None,
                          va="center", clip_on=False)
            artists[n] = (line, dot, lab, [(x, v) for x, v in zip(xv, series[n])])

        def draw(t):
            xmax = xv[0] + (xv[-1] - xv[0]) * t
            for n, (line, dot, lab, pts) in artists.items():
                seg = [(x, v) for x, v in pts if x <= xmax and v is not None]
                nxt = next(((x, v) for x, v in pts if x > xmax and v is not None), None)
                if seg and nxt and t < 1:
                    (x0, v0), (x1, v1) = seg[-1], nxt
                    seg = seg + [(xmax, v0 + (v1 - v0) * (xmax - x0) / (x1 - x0))]
                if not seg:
                    line.set_data([], []); dot.set_data([], []); lab.set_text("")
                    continue
                line.set_data([p[0] for p in seg], [p[1] for p in seg])
                dot.set_data([seg[-1][0]], [seg[-1][1]])
                lab.set_position((seg[-1][0] + (xv[-1] - xv[0]) * 0.012, seg[-1][1]))
                label = (f"{n}  " if len(artists) > 1 else "") + fmt_number(seg[-1][1], a.locale)
                lab.set_text(label)
            spread_labels()

        def spread_labels():
            """Push end labels apart vertically so they never overlap (display coordinates)."""
            labs = [v[2] for v in artists.values() if v[2].get_text()]
            if len(labs) < 2:
                return
            to_px, to_data = ax.transData, ax.transData.inverted()
            gap = 22 * base * 1.35 * 100 / 72          # font size in px, plus leading
            pts = sorted(((to_px.transform(l.get_position()), l) for l in labs), key=lambda p: p[0][1])
            ys = [p[0][1] for p in pts]
            for i in range(1, len(ys)):
                ys[i] = max(ys[i], ys[i - 1] + gap)
            for (xy, l), y in zip(pts, ys):
                l.set_position(to_data.transform((xy[0], y)))
        if a.marker_year:
            for m in a.marker_year.split(","):
                yr, _, txt = m.partition("=")
                ax.axvline(float(yr), color=th["muted"], linestyle="--", linewidth=2 * base)
                ax.text(float(yr), ax.get_ylim()[1], " " + (txt or yr), color=th["muted"], va="top",
                        fontsize=20 * base)
    else:
        horiz = a.kind == "hbar"
        k = len(names)
        width = 0.8 / k
        pos = list(range(len(xs)))
        bars = []
        for i, n in enumerate(names):
            off = [p - 0.4 + width * (i + 0.5) for p in pos]
            vals = [v or 0 for v in series[n]]
            cols = [(th["accent"] if (x in hl or n in hl) else th["other"]) if hl else color(i, n) for x in xs]
            if horiz:
                b = ax.barh(off, [0] * len(vals), height=width * 0.9, color=cols)
            else:
                b = ax.bar(off, [0] * len(vals), width=width * 0.9, color=cols, label=n)
            labs = [ax.text(0, 0, "", color=th["fg"], fontsize=20 * base, va="center" if horiz else "bottom",
                            ha="left" if horiz else "center") for _ in vals]
            bars.append((b, vals, labs, off))
        vmax = max(allv) * 1.15
        vmin = min(0, min(allv) * 1.15)
        (ax.set_xlim if horiz else ax.set_ylim)(vmin, vmax)
        if horiz:                                 # every bar carries its value: no value axis
            ax.set_yticks(pos); ax.set_yticklabels(xs, fontsize=24 * base); ax.invert_yaxis()
            ax.tick_params(axis="y", length=0)
            ax.xaxis.set_visible(False); ax.grid(False)
            ax.spines["bottom"].set_visible(False)
            if a.unit:
                fig.text(left, 0.09, a.unit, color=th["muted"], fontsize=20 * base)
        else:
            ax.set_xticks(pos); ax.set_xticklabels(xs, rotation=0 if len(xs) < 9 else 45,
                                                   ha="center" if len(xs) < 9 else "right")
            ax.yaxis.set_major_formatter(yfmt)
            if a.unit:
                ax.set_ylabel(a.unit, fontsize=20 * base)
        if k > 1 and not horiz:
            ax.legend(frameon=False, labelcolor=th["fg"], loc="upper left")

        def draw(t):
            e = ease(t)
            for b, vals, labs, off in bars:
                for rect, v, lab, o in zip(b, vals, labs, off):
                    cur = v * e
                    if horiz:
                        rect.set_width(cur); lab.set_position((max(cur, 0) + vmax * 0.01, o))
                    else:
                        rect.set_height(cur); lab.set_position((o, max(cur, 0)))
                    lab.set_text(fmt_number(cur, a.locale) if t > 0.05 else "")
    return fig, draw, W, H


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("kind", choices=["line", "bar", "hbar"])
    p.add_argument("csv")
    p.add_argument("--title", required=True)
    p.add_argument("--source", required=True, help="who published the numbers, e.g. 'World Bank WDI'")
    p.add_argument("--subtitle", help="what is measured, e.g. 'USD giá hiện hành, 1990-2023'")
    p.add_argument("--unit", help="axis unit, e.g. 'USD', '%%', 'triệu người'")
    p.add_argument("--note", help="small text bottom-right, e.g. 'Số 2024 là ước tính'")
    p.add_argument("--highlight", help="series (line) or categories (bar) to colour; the rest go grey")
    p.add_argument("--log", action="store_true", help="log y axis (long-run growth)")
    p.add_argument("--zero", action="store_true", help="line chart: start the y axis at 0")
    p.add_argument("--marker-year", help='vertical markers, e.g. "1986=Đổi Mới,2007=WTO"')
    p.add_argument("--top", type=int, help="hbar: keep the top N")
    p.add_argument("--ascending", action="store_true", help="hbar: smallest first")
    p.add_argument("--size", default="1920x1080")
    p.add_argument("--theme", choices=list(THEMES), default="dark")
    p.add_argument("--locale", choices=["vi", "en"], default="vi")
    p.add_argument("--animate", type=float, metavar="SECONDS", help="write an MP4 that draws the chart")
    p.add_argument("--hold", type=float, default=2.0, help="seconds to hold the final frame (animate)")
    p.add_argument("--fps", type=int, default=30)
    p.add_argument("-o", "--output")
    p.add_argument("--force", action="store_true")
    a = p.parse_args()
    if not os.path.isfile(a.csv):
        sys.exit(f"no such file: {a.csv}")
    ensure_matplotlib()

    out = a.output or os.path.splitext(a.csv)[0] + (".mp4" if a.animate else ".png")
    if os.path.exists(out) and not a.force:
        sys.exit(f"{out} exists. Use -o or --force.")
    fig, draw, W, H = build(a)

    if not a.animate:
        draw(1.0)
        fig.savefig(out, facecolor=fig.get_facecolor())
        print(f"Wrote {out}  [{W}x{H}]")
        return
    ff = shutil.which("ffmpeg")
    if not ff:
        sys.exit("--animate needs ffmpeg (brew install ffmpeg)")
    n = max(2, int(a.animate * a.fps))
    hold = int(a.hold * a.fps)
    proc = subprocess.Popen([ff, "-hide_banner", "-loglevel", "error", "-y", "-f", "rawvideo",
                             "-pix_fmt", "rgba", "-s", f"{W}x{H}", "-r", str(a.fps), "-i", "-",
                             "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18",
                             "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    try:
        for i in range(n + hold):
            draw(min(1.0, i / (n - 1)))
            fig.canvas.draw()
            proc.stdin.write(bytes(fig.canvas.buffer_rgba()))
    finally:
        proc.stdin.close()
        proc.wait()
    if proc.returncode:
        sys.exit("ffmpeg failed while encoding the animation")
    print(f"Wrote {out}  [{W}x{H}, {(n + hold) / a.fps:.1f}s @ {a.fps}fps]")


if __name__ == "__main__":
    main()
