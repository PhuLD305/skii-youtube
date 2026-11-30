#!/usr/bin/env python3
"""geo.py - maps, distances and areas for geography and history videos, from Natural Earth's
VIETNAM point-of-view boundaries (public domain), so Hoàng Sa and Trường Sa are drawn as Vietnam.

    python3 geo.py map --highlight VNM,LAO,KHM --title "Đông Dương" -o indochina.png
    python3 geo.py map --extent sea --highlight VNM --cities "Hà Nội,Bangkok,Jakarta"
    python3 geo.py map --extent world --highlight "Brazil,Việt Nam" --theme light
    python3 geo.py map --extent 95,125,0,25 --points "Malacca=2.2,102.25" --route "Singapore>Hong Kong"
    python3 geo.py distance "Hà Nội" "TP.HCM"              # great-circle km
    python3 geo.py distance 21.03,105.85 10.78,106.69 1.29,103.85
    python3 geo.py area VNM JPN DEU                        # km², and how many times Việt Nam

Sovereignty guard (always on): any map whose frame touches Biển Đông labels "QĐ. Hoàng Sa (Việt
Nam)" and "QĐ. Trường Sa (Việt Nam)" and names the sea "Biển Đông". A map that shows mainland
Việt Nam but not the islands gets an inset box with them. Vietnamese law penalises publishing maps
that misrepresent national sovereignty; do not turn this off, and never paste a map from another
source over it without checking.

Extents: world, asia, sea (Đông Nam Á), eastasia, europe, africa, americas, vietnam, or
"lon_min,lon_max,lat_min,lat_max". Default: fit the highlighted countries.
World-scale maps use the Equal Earth projection (true areas); regional maps use a simple
latitude-corrected projection.

Data (~18 MB, downloaded once) is cached in ~/.cache/yt-skills/geo. `map` needs matplotlib; if it is
missing and `uv` exists, the script re-runs itself with `uv run --with matplotlib`.
"""
import argparse, json, math, os, re, shutil, subprocess, sys, unicodedata, urllib.error, urllib.request

CACHE = os.path.expanduser("~/.cache/yt-skills/geo")
RAW = "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/"
COUNTRIES = "ne_10m_admin_0_countries_vnm.geojson"
PLACES = "ne_10m_populated_places_simple.geojson"
R_EARTH = 6371.0088

EXTENTS = {
    "world": (-180, 180, -60, 85), "asia": (25, 150, -12, 60), "sea": (90, 142, -12, 28),
    "eastasia": (95, 150, 0, 50), "europe": (-25, 45, 34, 72), "africa": (-20, 55, -36, 38),
    "americas": (-170, -30, -56, 75), "vietnam": (100, 119.5, 5.5, 24),
}
PARACEL = (111.0, 113.0, 15.6, 17.2)      # Quần đảo Hoàng Sa
SPRATLY = (111.4, 117.8, 6.0, 11.6)       # Quần đảo Trường Sa
VN_MAINLAND = (102.1, 109.5, 8.4, 23.4)
EAST_SEA = (105.0, 121.0, 3.0, 23.0)

ALIASES = {  # Vietnamese spellings Natural Earth does not carry
    "tphcm": "Ho Chi Minh City", "tphochiminh": "Ho Chi Minh City", "hcm": "Ho Chi Minh City",
    "saigon": "Ho Chi Minh City", "hochiminh": "Ho Chi Minh City", "thanhphohochiminh": "Ho Chi Minh City",
    "backinh": "Beijing", "thuonghai": "Shanghai", "quangchau": "Guangzhou", "hongkong": "Hong Kong",
    "matxcova": "Moscow", "moskva": "Moscow", "luanoon": "London", "london": "London", "pari": "Paris",
    "oasinhton": "Washington, D.C.", "washington": "Washington, D.C.", "niuooc": "New York",
    "newyork": "New York", "tokyo": "Tokyo", "dongkinh": "Tokyo", "seoul": "Seoul", "hanthanh": "Seoul",
    "viengchan": "Vientiane", "phnompenh": "Phnom Penh", "bangkok": "Bangkok", "manila": "Manila",
}


# ---------------------------------------------------------------- data

def http_get(url, timeout=120):
    import ssl
    req = urllib.request.Request(url, headers={"User-Agent": "yt-skills/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.read()
    except urllib.error.URLError as e:
        if not isinstance(getattr(e, "reason", None), ssl.SSLError):
            raise
    r = subprocess.run(["curl", "-sfL", "--max-time", str(timeout), url], capture_output=True)
    if r.returncode:
        raise RuntimeError(f"download failed (curl exit {r.returncode}): {url}")
    return r.stdout


def load(name):
    path = os.path.join(CACHE, name)
    if not os.path.exists(path):
        os.makedirs(CACHE, exist_ok=True)
        print(f"Downloading {name} (once) ...", file=sys.stderr, flush=True)
        data = http_get(RAW + name)
        with open(path + ".part", "wb") as f:
            f.write(data)
        os.replace(path + ".part", path)
    with open(path, encoding="utf-8") as f:
        return json.load(f)["features"]


def key(s):
    s = unicodedata.normalize("NFD", str(s)).replace("đ", "d").replace("Đ", "D")
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]", "", s.lower())


def polys(geom):
    if geom["type"] == "Polygon":
        return [geom["coordinates"]]
    if geom["type"] == "MultiPolygon":
        return geom["coordinates"]
    return []


def bbox_of(feats):
    xs, ys = [], []
    for f in feats:
        for poly in polys(f["geometry"]):
            for x, y in poly[0]:
                xs.append(x); ys.append(y)
    return min(xs), max(xs), min(ys), max(ys)


def find_countries(feats, spec):
    out = []
    for raw in [s.strip() for s in spec.split(",") if s.strip()]:
        k = key(raw)
        hit = [f for f in feats if k in {key(f["properties"].get(n) or "") for n in
               ("ADM0_A3", "ISO_A3", "NAME", "NAME_EN", "NAME_VI", "NAME_LONG", "ADMIN")}]
        if not hit:
            sys.exit(f"country not found: {raw!r} (use ISO3 like VNM, or the English/Vietnamese name)")
        out.extend(hit)
    return out


def find_place(text, places):
    m = re.fullmatch(r"\s*(-?\d+(\.\d+)?)\s*,\s*(-?\d+(\.\d+)?)\s*", text)
    if m:
        return text.strip(), float(m.group(1)), float(m.group(3))
    k = key(text)
    target = key(ALIASES.get(k, text))
    best = None
    for f in places:
        p = f["properties"]
        names = {key(p.get("name") or ""), key(p.get("nameascii") or "")} | \
                {key(n) for n in (p.get("namealt") or "").split("|") if n}
        if target in names:
            if best is None or (p.get("pop_max") or 0) > (best.get("pop_max") or 0):
                best = p
    if not best:
        sys.exit(f"place not found: {text!r}. Give coordinates instead: \"Name=lat,lon\"")
    return text.strip(), float(best["latitude"]), float(best["longitude"])


# ---------------------------------------------------------------- geometry

def haversine(lat1, lon1, lat2, lon2):
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * R_EARTH * math.asin(math.sqrt(a))


def great_circle(lat1, lon1, lat2, lon2, n=64):
    p1, l1, p2, l2 = map(math.radians, (lat1, lon1, lat2, lon2))
    d = 2 * math.asin(math.sqrt(math.sin((p2 - p1) / 2) ** 2 +
                                math.cos(p1) * math.cos(p2) * math.sin((l2 - l1) / 2) ** 2))
    if d == 0:
        return [(lon1, lat1)]
    pts = []
    for i in range(n + 1):
        f = i / n
        A, B = math.sin((1 - f) * d) / math.sin(d), math.sin(f * d) / math.sin(d)
        x = A * math.cos(p1) * math.cos(l1) + B * math.cos(p2) * math.cos(l2)
        y = A * math.cos(p1) * math.sin(l1) + B * math.cos(p2) * math.sin(l2)
        z = A * math.sin(p1) + B * math.sin(p2)
        pts.append((math.degrees(math.atan2(y, x)), math.degrees(math.atan2(z, math.hypot(x, y)))))
    return pts


A1, A2, A3, A4, M = 1.340264, -0.081106, 0.000893, 0.003796, math.sqrt(3) / 2


def equal_earth(lon, lat):
    """Equal Earth projection (Šavrič, Patterson & Jenny 2018) in km. Equal-area: planar area of
    projected polygons is their true area on the sphere."""
    lam, phi = math.radians(lon), math.radians(lat)
    t = math.asin(M * math.sin(phi))
    t2 = t * t; t6 = t2 ** 3
    x = 2 * math.sqrt(3) * lam * math.cos(t) / (3 * (9 * A4 * t6 * t2 + 7 * A3 * t6 + 3 * A2 * t2 + A1))
    y = t * (A1 + A2 * t2 + t6 * (A3 + A4 * t2))
    return x * R_EARTH, y * R_EARTH


def ring_area(ring):
    pts = [equal_earth(x, y) for x, y in ring]
    s = 0.0
    for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1]):
        s += x1 * y2 - x2 * y1
    return abs(s) / 2


def feature_area(f):
    return sum(ring_area(p[0]) - sum(ring_area(h) for h in p[1:]) for p in polys(f["geometry"]))


def intersects(b, e):
    return not (b[1] < e[0] or b[0] > e[1] or b[3] < e[2] or b[2] > e[3])


def inside(b, e):
    return b[0] >= e[0] and b[1] <= e[1] and b[2] >= e[2] and b[3] <= e[3]


# ---------------------------------------------------------------- commands

def cmd_distance(a):
    places = load(PLACES) if any(not re.fullmatch(r"\s*-?[\d.]+\s*,\s*-?[\d.]+\s*", p) for p in a.places) else []
    pts = [find_place(p, places) for p in a.places]
    if len(pts) < 2:
        sys.exit("give at least two places")
    total = 0.0
    for (n1, la1, lo1), (n2, la2, lo2) in zip(pts, pts[1:]):
        d = haversine(la1, lo1, la2, lo2)
        total += d
        print(f"  {n1} ({la1:.2f}; {lo1:.2f}) -> {n2} ({la2:.2f}; {lo2:.2f}): " + f"{d:,.0f} km".replace(",", "."))
    if len(pts) > 2:
        print(f"  total: {total:,.0f} km".replace(",", "."))
    print("Đường chim bay (great-circle) giữa tâm thành phố. Đường bộ / đường biển thực tế dài hơn; "
          "đừng gọi đây là 'quãng đường đi'.")


def cmd_area(a):
    feats = load(COUNTRIES)
    vn = find_countries(feats, "VNM")[0]
    vn_a = feature_area(vn)
    for f in find_countries(feats, ",".join(a.countries)):
        p = f["properties"]
        ar = feature_area(f)
        name = p.get("NAME_VI") or p["NAME"]
        print(f"  {name:<24} ≈ {ar:>12,.0f} km²".replace(",", ".") +
              (f"   ≈ {ar / vn_a:.2f} lần Việt Nam" if p["ADM0_A3"] != "VNM" else ""))
    print("Tính từ đa giác Natural Earth 1:10m trên phép chiếu đồng diện tích: dùng để SO SÁNH. "
          "Con số đọc trong video phải lấy từ nguồn chính thức (diện tích có/không gồm mặt nước khác nhau).")


def ensure_matplotlib():
    try:
        import matplotlib  # noqa: F401
        return
    except ImportError:
        pass
    if os.environ.get("YT_GEO_VIA_UV") or not shutil.which("uv"):
        sys.exit("matplotlib missing. Install it: pip install matplotlib  (or brew install uv)")
    env = dict(os.environ, YT_GEO_VIA_UV="1")
    sys.exit(subprocess.call([shutil.which("uv"), "run", "--quiet", "--no-project", "--python", "3.12",
                              "--with", "matplotlib", "python", os.path.abspath(__file__)] + sys.argv[1:],
                             env=env))


THEMES = {
    "dark": {"sea": "#0f1b26", "land": "#2b3640", "edge": "#43515e", "hl": "#f2a93b", "fg": "#e8eaed",
             "muted": "#8a99a6", "route": "#4fb3d9", "halo": "#0f1b26"},
    "light": {"sea": "#d6e6f2", "land": "#f4f1ea", "edge": "#b5b0a4", "hl": "#d9480f", "fg": "#1b1f23",
              "muted": "#5f6b75", "route": "#1971c2", "halo": "#ffffff"},
}


def cmd_map(a):
    ensure_matplotlib()
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import matplotlib.patheffects as pe
    from matplotlib.collections import PatchCollection
    from matplotlib.patches import PathPatch
    from matplotlib.path import Path

    feats = load(COUNTRIES)
    th = THEMES[a.theme]
    W, H = (int(v) for v in a.size.lower().split("x"))
    base = min(W, H) / 1080.0
    vi = a.locale == "vi"
    hl = find_countries(feats, a.highlight) if a.highlight else []
    hl_ids = {f["properties"]["ADM0_A3"] for f in hl}
    places = load(PLACES) if a.cities else []
    pts = []
    if a.cities:
        pts += [find_place(c, places) for c in a.cities.split(",") if c.strip()]
    if a.points:
        for item in a.points.split(";"):
            name, _, ll = item.partition("=")
            la, _, lo = ll.partition(",")
            try:
                pts.append((name.strip(), float(la), float(lo)))
            except ValueError:
                sys.exit(f"bad --points item {item!r}; use Name=lat,lon;Name2=lat,lon")
    route = []
    if a.route:
        names = [s.strip() for s in a.route.split(">")]
        known = {key(n): (n, la, lo) for n, la, lo in pts}
        for n in names:
            route.append(known.get(key(n)) or find_place(n, places or load(PLACES)))

    # extent
    if a.extent in EXTENTS:
        ext = list(EXTENTS[a.extent])
    elif a.extent:
        try:
            ext = [float(v) for v in a.extent.split(",")]
            assert len(ext) == 4 and ext[0] < ext[1] and ext[2] < ext[3]
        except (ValueError, AssertionError):
            sys.exit("--extent: a preset name or lon_min,lon_max,lat_min,lat_max")
    else:
        boxes = [bbox_of([f]) for f in hl] + [(lo, lo, la, la) for _, la, lo in pts + route]
        if not boxes:
            ext = list(EXTENTS["world"])
        else:
            x0, x1 = min(b[0] for b in boxes), max(b[1] for b in boxes)
            y0, y1 = min(b[2] for b in boxes), max(b[3] for b in boxes)
            if x1 - x0 > 250:
                ext = list(EXTENTS["world"])
            else:
                dx, dy = max(x1 - x0, 4), max(y1 - y0, 4)
                ext = [x0 - dx * 0.25, x1 + dx * 0.25, y0 - dy * 0.25, y1 + dy * 0.25]
    world = ext[1] - ext[0] > 150

    fig = plt.figure(figsize=(W / 100, H / 100), dpi=100, facecolor=th["sea"])
    header = 0.0
    ax = fig.add_axes([0, 0, 1, 1])               # full bleed; title and source sit on bands
    ax.set_facecolor(th["sea"])
    ax.axis("off")

    if world:
        proj = equal_earth
        aspect = 1.0
    else:
        lat0 = math.radians((ext[2] + ext[3]) / 2)
        proj = lambda lon, lat: (lon, lat)
        aspect = 1 / math.cos(lat0)
        # grow the frame to the axes' shape so nothing is stretched or letterboxed
        ax_w, ax_h = W, H
        span_x = (ext[1] - ext[0]) * math.cos(lat0)
        span_y = ext[3] - ext[2]
        want = ax_w / ax_h
        if span_x / span_y < want:
            grow = (span_y * want / math.cos(lat0) - (ext[1] - ext[0])) / 2
            ext[0] -= grow; ext[1] += grow
        else:
            grow = (span_x / want - span_y) / 2
            ext[2] -= grow; ext[3] += grow
        ext[2], ext[3] = max(ext[2], -85), min(ext[3], 85)

    def draw_countries(axis, frame, inset=False):
        land, hil = [], []
        for f in feats:
            b = bbox_of([f])
            if not world and not intersects(b, frame):
                continue
            verts, codes = [], []
            for poly in polys(f["geometry"]):
                for ring in poly:
                    pr = [proj(x, y) for x, y in ring]
                    verts += pr
                    codes += [Path.MOVETO] + [Path.LINETO] * (len(pr) - 2) + [Path.CLOSEPOLY]
            if not verts:
                continue
            patch = PathPatch(Path(verts, codes))
            (hil if f["properties"]["ADM0_A3"] in hl_ids else land).append(patch)
        lw = (0.6 if inset else 0.9) * base
        axis.add_collection(PatchCollection(land, facecolor=th["land"], edgecolor=th["edge"], linewidth=lw))
        axis.add_collection(PatchCollection(hil, facecolor=th["hl"], edgecolor=th["edge"], linewidth=lw))

    placed = []                                   # label boxes already on the map (pixels)

    def fits(artist, force=False):
        """Keep a label only if it does not overlap one placed earlier. Callers go in priority
        order, so sovereignty labels and cities win over country names."""
        fig.canvas.draw_idle()
        bb = artist.get_window_extent(renderer=fig.canvas.get_renderer()).expanded(1.06, 1.15)
        top_px = ((0.105 + (0.05 if a.subtitle else 0)) * 1080 if a.title else 0) * base * H / H
        off = bb.x0 < 0 or bb.x1 > W or bb.y0 < 0.055 * 1080 * base or bb.y1 > H - top_px
        if not force and (off or any(bb.overlaps(o) for o in placed)):
            artist.remove()
            return False
        placed.append(bb)
        return True

    def text(axis, lon, lat, s, size, color=None, weight=None, ha="center", style=None, force=False):
        x, y = proj(lon, lat)
        t = axis.text(x, y, s, fontsize=size * base, color=color or th["fg"], ha=ha, va="center",
                      fontweight=weight, fontstyle=style, zorder=6,
                      path_effects=[pe.withStroke(linewidth=4 * base, foreground=th["halo"])])
        return fits(t, force) if axis is ax else True

    def sovereignty(axis, frame, size=1.0):
        vn_color = th["hl"] if "VNM" in hl_ids else th["fg"]
        drew = False
        for box, centre, label_vi, label_en in (
                (PARACEL, (111.9, 16.4), "QĐ. Hoàng Sa\n(Việt Nam)", "Paracel Is.\n(Viet Nam)"),
                (SPRATLY, (114.3, 9.6), "QĐ. Trường Sa\n(Việt Nam)", "Spratly Is.\n(Viet Nam)")):
            if not (frame[0] <= centre[0] <= frame[1] and frame[2] <= centre[1] <= frame[3]):
                continue
            vn = next(f for f in feats if f["properties"]["ADM0_A3"] == "VNM")
            for poly in polys(vn["geometry"]):
                ring = poly[0]
                cx = sum(p[0] for p in ring) / len(ring); cy = sum(p[1] for p in ring) / len(ring)
                if box[0] <= cx <= box[1] and box[2] <= cy <= box[3]:
                    x, y = proj(cx, cy)
                    axis.plot(x, y, "o", markersize=4.5 * base * size, color=vn_color,
                              markeredgecolor=th["halo"], markeredgewidth=0.8 * base, zorder=5)
            text(axis, centre[0] + 1.6, centre[1], label_vi if vi else label_en, 17 * size,
                 color=vn_color, weight="bold", ha="left", force=True)
            drew = True
        if intersects(EAST_SEA, frame) and frame[1] - frame[0] < 150:
            text(axis, 113.6, 13.2, "BIỂN ĐÔNG" if vi else "EAST SEA", 22 * size, color=th["muted"], style="italic")
        return drew

    draw_countries(ax, ext)
    if world:
        xs = [proj(x, y)[0] for x in (-180, 180) for y in range(-60, 86, 5)]
        ys = [proj(0, y)[1] for y in (-60, 85)]
        ax.set_xlim(min(xs), max(xs)); ax.set_ylim(ys[0], ys[1])
    else:
        ax.set_xlim(ext[0], ext[1]); ax.set_ylim(ext[2], ext[3])
    ax.set_aspect(aspect)

    frame = EXTENTS["world"] if world else tuple(ext)
    on_islands = sovereignty(ax, frame, 0.8 if world else 1.0)

    for n, la, lo in pts:
        x, y = proj(lo, la)
        ax.plot(x, y, "o", markersize=11 * base, color=th["fg"], markeredgecolor=th["halo"],
                markeredgewidth=2 * base, zorder=7)
        fits(ax.annotate(n, (x, y), xytext=(10 * base, 6 * base), textcoords="offset points",
                         fontsize=20 * base, color=th["fg"], fontweight="bold", zorder=8,
                         path_effects=[pe.withStroke(linewidth=4 * base, foreground=th["halo"])]), True)
    for (n1, la1, lo1), (n2, la2, lo2) in zip(route, route[1:]):
        seg = [proj(x, y) for x, y in great_circle(la1, lo1, la2, lo2)]
        ax.plot([p[0] for p in seg], [p[1] for p in seg], color=th["route"], linewidth=4 * base,
                linestyle="--", zorder=6, solid_capstyle="round")
    for n, la, lo in route:
        if not any(key(n) == key(p[0]) for p in pts):
            x, y = proj(lo, la)
            ax.plot(x, y, "o", markersize=9 * base, color=th["route"], zorder=7)
            fits(ax.annotate(n, (x, y), xytext=(8 * base, 6 * base), textcoords="offset points",
                             fontsize=18 * base, color=th["fg"], zorder=8,
                             path_effects=[pe.withStroke(linewidth=4 * base, foreground=th["halo"])]), True)

    if a.labels:
        span = ext[1] - ext[0]
        maxrank = 2.5 if world else (5 if span > 50 else 7)
        cands = []
        for f in feats:
            p = f["properties"]
            lx, ly = p.get("LABEL_X"), p.get("LABEL_Y")
            if lx is None or (p.get("MIN_LABEL") or 99) > maxrank:
                continue
            if not world and not (ext[0] <= lx <= ext[1] and ext[2] <= ly <= ext[3]):
                continue
            big = p["ADM0_A3"] in hl_ids
            b = bbox_of([f])
            if not big and max(b[1] - b[0], b[3] - b[2]) < span * 0.025:
                continue                          # Hong Kong, Macao...: too small to label here
            cands.append((0 if big else 1, p.get("LABELRANK") or 9, -(p.get("POP_EST") or 0), lx, ly, p, big))
        for *_, lx, ly, p, big in sorted(cands, key=lambda c: c[:3]):
            name = (p.get("NAME_VI") if vi else p.get("NAME_EN")) or p["NAME"]
            if not big and len(name) > 18 and world:
                name = p.get("NAME") if len(p.get("NAME") or "") < len(name) else name
            if not big:
                text(ax, lx, ly, name, 16, color=th["muted"])
                continue
            # a highlighted country must keep its name: try the centre, then beside the country
            b = bbox_of([f for f in feats if f["properties"] is p])
            pad = (ext[1] - ext[0]) * 0.008
            dy = (ext[3] - ext[2]) * 0.05
            for cx, cy, ha in ((lx, ly, "center"), (lx, ly - dy, "center"), (lx, ly + dy, "center"),
                               (b[0] - pad, ly, "right"), (b[1] + pad, ly, "left"),
                               (lx, b[2] - pad * 3, "center")):
                if text(ax, cx, cy, name, 22, weight="bold", ha=ha):
                    break
            else:
                text(ax, lx, ly, name, 22, weight="bold", force=True)

    # inset when the mainland is on the map but the archipelagos are not
    shows_vn = intersects(VN_MAINLAND, frame)
    islands_in = all(frame[0] <= x <= frame[1] and frame[2] <= y <= frame[3]
                     for x, y in ((111.9, 16.4), (114.3, 9.6)))
    inset_used = False
    if shows_vn and not islands_in and not world and a.inset != "off":
        iw = 0.24 if W >= H else 0.36
        ih = iw * W / H * (18.5 / 17.5)
        iax = fig.add_axes([1 - iw - 0.015, 0.075, iw, min(ih, 0.42)])
        iax.set_facecolor(th["sea"])
        for s in iax.spines.values():
            s.set_edgecolor(th["muted"]); s.set_linewidth(1.5 * base)
        iax.set_xticks([]); iax.set_yticks([])
        ie = (104.0, 121.5, 4.5, 23.0)
        draw_countries(iax, ie, inset=True)
        iax.set_xlim(ie[0], ie[1]); iax.set_ylim(ie[2], ie[3]); iax.set_aspect(1 / math.cos(math.radians(14)))
        sovereignty(iax, ie, 0.62)
        inset_used = True

    from matplotlib.patches import Rectangle
    if a.title:
        band = 0.105 + (0.05 if a.subtitle else 0)
        fig.patches.append(Rectangle((0, 1 - band * 1080 / H), 1, band * 1080 / H, transform=fig.transFigure,
                                     facecolor=th["sea"], alpha=0.82, zorder=9))
    fig.patches.append(Rectangle((0, 0), 1, 0.055 * 1080 / H, transform=fig.transFigure,
                                 facecolor=th["sea"], alpha=0.82, zorder=9))
    if a.title:
        fig.text(0.04, 0.965, a.title, color=th["fg"], fontsize=44 * base, fontweight="bold", va="top", zorder=10)
    if a.subtitle:
        fig.text(0.04, 0.965 - 0.062 * (1080 / H) * base * 1.0, a.subtitle, color=th["muted"],
                 fontsize=24 * base, va="top", zorder=10)
    src = a.source or ("Natural Earth (góc nhìn Việt Nam), phạm vi công cộng" if vi
                       else "Natural Earth (Viet Nam point of view), public domain")
    fig.text(0.04, 0.022, ("Nguồn bản đồ: " if vi else "Map: ") + src, color=th["muted"], fontsize=17 * base, zorder=10)

    out = a.output or "map.png"
    if os.path.exists(out) and not a.force:
        sys.exit(f"{out} exists. Use -o or --force.")
    fig.savefig(out, facecolor=fig.get_facecolor())
    notes = []
    if on_islands:
        notes.append("Hoàng Sa/Trường Sa labelled")
    if inset_used:
        notes.append("inset with Hoàng Sa/Trường Sa added")
    print(f"Wrote {out}  [{W}x{H}, {'Equal Earth' if world else 'regional'}; "
          f"extent {ext[0]:.1f},{ext[1]:.1f},{ext[2]:.1f},{ext[3]:.1f}]" + (f"  ({'; '.join(notes)})" if notes else ""))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("map", help="render a map PNG")
    s.add_argument("--highlight", help="countries to colour: ISO3 or names, comma separated")
    s.add_argument("--extent", help="preset (world, asia, sea, eastasia, europe, africa, americas, vietnam) or lon0,lon1,lat0,lat1")
    s.add_argument("--labels", action=argparse.BooleanOptionalAction, default=True, help="country names")
    s.add_argument("--cities", help="city names from Natural Earth, comma separated")
    s.add_argument("--points", help='custom points: "Name=lat,lon;Name2=lat,lon"')
    s.add_argument("--route", help='great-circle route: "Hà Nội>Singapore>Jakarta"')
    s.add_argument("--title"); s.add_argument("--subtitle")
    s.add_argument("--source", help="override the source line (keep Natural Earth in it)")
    s.add_argument("--inset", choices=["auto", "off"], default="auto",
                   help="Hoàng Sa/Trường Sa inset when they are outside the frame (default auto)")
    s.add_argument("--size", default="1920x1080")
    s.add_argument("--theme", choices=list(THEMES), default="dark")
    s.add_argument("--locale", choices=["vi", "en"], default="vi")
    s.add_argument("-o", "--output")
    s.add_argument("--force", action="store_true")
    s.set_defaults(fn=cmd_map)

    s = sub.add_parser("distance", help="great-circle distance between places")
    s.add_argument("places", nargs="+", help='city names or "lat,lon"')
    s.set_defaults(fn=cmd_distance)

    s = sub.add_parser("area", help="approximate areas, compared with Việt Nam")
    s.add_argument("countries", nargs="+")
    s.set_defaults(fn=cmd_area)

    a = p.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
