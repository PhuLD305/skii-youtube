#!/usr/bin/env python3
"""analytics.py - your channel's numbers from the YouTube Analytics API and Reporting API, so the
diagnose / publish / retention skills stop working from numbers copied by hand.

    python3 analytics.py auth                         # once (same OAuth client as yt-upload)
    python3 analytics.py channel --days 28            # totals vs the previous 28 days
    python3 analytics.py videos --days 28 --top 20    # per video: views, watch time, AVD%, subs
    python3 analytics.py video VIDEO_ID               # one video: days 1-14, traffic sources, devices
    python3 analytics.py video VIDEO_ID --retention retention.csv   # curve for yt-retention
    python3 analytics.py ypp                          # Partner Program progress (now and from 2027-02-01)
    python3 analytics.py reach setup                  # once: ask YouTube to start daily reach reports
    python3 analytics.py reach fetch                  # download them (impressions + CTR)
    python3 analytics.py reach VIDEO_ID               # impressions / CTR of one video, by traffic source

What the API can and cannot give:
  - Analytics API: views, watch time, average view duration / %, subscribers, likes, comments,
    shares, traffic sources, devices, countries, the retention curve. No impressions, no CTR.
  - Impressions and CTR exist only in the Reporting API's reach reports, as daily bulk files.
    `reach setup` creates the jobs; the first files arrive about 48 h later, with up to 30 days
    of history before the setup date. Nothing before that can be fetched.
  - All API data lags 2-3 days and the newest days still change. The "hour 13" check in
    yt-publish needs Studio's real-time panel, not this tool.

Credentials: the OAuth client file of yt-upload (~/.config/yt-upload/client_secret.json); this tool
keeps its own read-only token in token_analytics.json. Needs google-api-python-client and
google-auth-oauthlib; if missing and `uv` exists, the script re-runs itself with them.
"""
import argparse, csv, datetime as dt, glob, io, json, os, shutil, statistics, subprocess, sys

CONF = os.path.expanduser(os.environ.get("YT_UPLOAD_DIR", "~/.config/yt-upload"))
SECRET = os.path.join(CONF, "client_secret.json")
TOKEN = os.path.join(CONF, "token_analytics.json")
REACH_DIR = os.path.join(CONF, "reach")
SCOPES = ["https://www.googleapis.com/auth/yt-analytics.readonly",
          "https://www.googleapis.com/auth/youtube.readonly"]
REACH_TYPES = {"channel_reach_basic_a1": "yt-skills reach basic",
               "channel_reach_combined_a1": "yt-skills reach by source"}
SOURCES = {  # Analytics API insightTrafficSourceType
    "YT_SEARCH": "Tìm kiếm YouTube", "RELATED_VIDEO": "Video đề xuất", "SUBSCRIBER": "Trang chủ/Duyệt",
    "YT_CHANNEL": "Trang kênh", "SHORTS": "Lướt Shorts", "EXT_URL": "Bên ngoài", "NOTIFICATION": "Thông báo",
    "PLAYLIST": "Danh sách phát", "YT_PLAYLIST_PAGE": "Trang danh sách phát", "END_SCREEN": "Màn hình kết thúc",
    "NO_LINK_OTHER": "Trực tiếp/không rõ", "YT_OTHER_PAGE": "Trang YouTube khác", "HASHTAGS": "Trang hashtag",
    "ADVERTISING": "Quảng cáo", "ANNOTATION": "Thẻ", "NO_LINK_EMBEDDED": "Nhúng", "SOUND_PAGE": "Trang âm thanh",
    "LIVE_REDIRECT": "Chuyển hướng live", "PRODUCT_PAGE": "Trang sản phẩm", "CAMPAIGN_CARD": "Chiến dịch",
}
REACH_SOURCES = {"0": "Trực tiếp/không rõ", "1": "Quảng cáo", "3": "Trang chủ/Duyệt", "4": "Trang kênh",
                 "5": "Tìm kiếm YouTube", "7": "Video đề xuất", "8": "Trang YouTube khác", "9": "Bên ngoài",
                 "11": "Thẻ", "14": "Danh sách phát", "17": "Thông báo", "18": "Trang danh sách phát",
                 "20": "Màn hình kết thúc", "24": "Lướt Shorts", "26": "Trang hashtag"}
YPP_NOW = {"subs": 1000, "hours": 4000, "shorts": 10_000_000}
YPP_2027 = {"subs": 1000, "hours": 8000, "shorts": 20_000_000, "from": "2027-02-01"}
YPP_EXPANDED = {"subs": 500, "hours": 3000, "shorts": 3_000_000, "uploads90": 3}


# ---------------------------------------------------------------- setup

def ensure_libs():
    try:
        import googleapiclient, google_auth_oauthlib  # noqa: F401
        return
    except ImportError:
        pass
    if os.environ.get("YT_ANALYTICS_VIA_UV") or not shutil.which("uv"):
        sys.exit("Missing libraries: pip install google-api-python-client google-auth-oauthlib")
    env = dict(os.environ, YT_ANALYTICS_VIA_UV="1")
    sys.exit(subprocess.call([shutil.which("uv"), "run", "--quiet", "--no-project", "--python", "3.12",
                              "--with", "google-api-python-client", "--with", "google-auth-oauthlib",
                              "python", os.path.abspath(__file__)] + sys.argv[1:], env=env))


def creds(interactive=False):
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    c = Credentials.from_authorized_user_file(TOKEN, SCOPES) if os.path.exists(TOKEN) else None
    if c and c.valid:
        return c
    if c and c.expired and c.refresh_token:
        try:
            c.refresh(Request()); save(c); return c
        except Exception:
            c = None
    if not interactive:
        sys.exit("Not signed in (or the token expired). Run: python3 analytics.py auth")
    if not os.path.exists(SECRET):
        sys.exit(f"No OAuth client at {SECRET}. Set it up once as described in yt-upload/SKILL.md (Setup), "
                 "and also enable 'YouTube Analytics API' and 'YouTube Reporting API' in that Google Cloud project.")
    c = InstalledAppFlow.from_client_secrets_file(SECRET, SCOPES).run_local_server(port=0, prompt="consent")
    save(c)
    return c


def save(c):
    os.makedirs(CONF, mode=0o700, exist_ok=True)
    fd = os.open(TOKEN, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f:
        f.write(c.to_json())


def svc(name, version):
    from googleapiclient.discovery import build
    return build(name, version, credentials=creds(), cache_discovery=False)


def api_error(e):
    try:
        from googleapiclient.errors import HttpError
        if isinstance(e, HttpError):
            msg = json.loads(e.content.decode()).get("error", {}).get("message", str(e))
            hint = ""
            if e.resp.status == 403 and "has not been used" in msg:
                hint = "\n  Enable the API in the Google Cloud project of your OAuth client, then retry."
            elif e.resp.status == 403:
                hint = "\n  Is the signed-in account the channel owner? Run auth again with the right account."
            sys.exit(f"API error {e.resp.status}: {msg[:300]}{hint}")
    except ImportError:
        pass
    raise e


# ---------------------------------------------------------------- helpers

def today():
    return dt.date.today()


def span(days, end_lag=2):
    end = today() - dt.timedelta(days=end_lag)
    return end - dt.timedelta(days=days - 1), end


def query(**kw):
    try:
        r = svc("youtubeAnalytics", "v2").reports().query(ids="channel==MINE", **kw).execute()
    except Exception as e:
        api_error(e)
    cols = [h["name"] for h in r.get("columnHeaders", [])]
    return [dict(zip(cols, row)) for row in r.get("rows", []) or []]


def video_meta(ids):
    out = {}
    yt = svc("youtube", "v3")
    for i in range(0, len(ids), 50):
        try:
            r = yt.videos().list(part="snippet,contentDetails,status", id=",".join(ids[i:i + 50])).execute()
        except Exception as e:
            api_error(e)
        for v in r.get("items", []):
            out[v["id"]] = {"title": v["snippet"]["title"], "published": v["snippet"]["publishedAt"][:10],
                            "duration": iso_seconds(v["contentDetails"]["duration"]),
                            "privacy": v["status"]["privacyStatus"]}
    return out


def iso_seconds(s):
    import re
    m = re.fullmatch(r"P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", s or "")
    if not m:
        return 0
    d, h, mi, se = (int(x or 0) for x in m.groups())
    return d * 86400 + h * 3600 + mi * 60 + se


def n(v):
    v = float(v or 0)
    for lim, w in ((1e6, "M"), (1e3, "K")):
        if abs(v) >= lim:
            return f"{v / lim:.1f}".rstrip("0").rstrip(".").replace(".", ",") + w
    return f"{v:.0f}"


def mmss(sec):
    sec = int(round(float(sec or 0)))
    return f"{sec // 60}:{sec % 60:02d}"


def pct(a, b):
    return f"{(a - b) / b * 100:+.0f}%" if b else "—"


def lag_note():
    print(f"  (dữ liệu API trễ 2-3 ngày; tính đến {today() - dt.timedelta(days=2)}, các ngày cuối còn thay đổi)")


# ---------------------------------------------------------------- commands

def cmd_auth(a):
    creds(interactive=True)
    r = svc("youtube", "v3").channels().list(part="snippet,statistics", mine=True).execute()
    it = (r.get("items") or [{}])[0]
    print(f"Signed in (read-only). Channel: {it.get('snippet', {}).get('title', '?')}, "
          f"{n(it.get('statistics', {}).get('subscriberCount'))} subscribers. Token: {TOKEN}")


METRICS = "views,estimatedMinutesWatched,averageViewDuration,averageViewPercentage,subscribersGained,subscribersLost,likes,comments,shares"


def cmd_channel(a):
    s, e = span(a.days)
    ps, pe = s - dt.timedelta(days=a.days), s - dt.timedelta(days=1)
    cur = (query(startDate=str(s), endDate=str(e), metrics=METRICS) or [{}])[0]
    prev = (query(startDate=str(ps), endDate=str(pe), metrics=METRICS) or [{}])[0]
    print(f"Kênh, {s} → {e} ({a.days} ngày) so với {a.days} ngày trước đó")
    for k, label in (("views", "view"), ("estimatedMinutesWatched", "phút xem"), ("averageViewDuration", "thời lượng xem TB (s)"),
                     ("averageViewPercentage", "% xem TB"), ("subscribersGained", "sub mới"), ("subscribersLost", "sub mất"),
                     ("likes", "like"), ("comments", "bình luận"), ("shares", "chia sẻ")):
        c, p = float(cur.get(k) or 0), float(prev.get(k) or 0)
        print(f"  {label:<24} {n(c):>8}   trước {n(p):>8}   {pct(c, p)}")
    net = float(cur.get("subscribersGained") or 0) - float(cur.get("subscribersLost") or 0)
    print(f"  sub ròng: {net:+.0f}")
    lag_note()


def cmd_videos(a):
    s, e = span(a.days)
    rows = query(startDate=str(s), endDate=str(e), metrics=METRICS, dimensions="video",
                 sort="-views", maxResults=min(a.top, 200))
    if not rows:
        sys.exit("no video data in that period")
    meta = video_meta([r["video"] for r in rows])
    print(f"Top {len(rows)} video theo view, {s} → {e}")
    print(f"  {'view':>7} {'giờ xem':>7} {'AVD':>6} {'AVD%':>5} {'sub+':>5}  {'đăng':<10} {'dài':>6}  tiêu đề")
    for r in rows:
        m = meta.get(r["video"], {})
        print(f"  {n(r['views']):>7} {n(float(r['estimatedMinutesWatched']) / 60):>7} {mmss(r['averageViewDuration']):>6} "
              f"{float(r['averageViewPercentage']):>4.0f}% {int(r['subscribersGained']):>5}  {m.get('published', '?'):<10} "
              f"{mmss(m.get('duration', 0)):>6}  {m.get('title', r['video'])[:60]}")
    reach = load_reach()
    if reach:
        print("\n  impressions / CTR cùng kỳ (Reporting API):")
        for r in rows[:10]:
            imp, ctr = reach_sum(reach, r["video"], s, e)
            if imp:
                print(f"    {n(imp):>7} imp  CTR {ctr:.1f}%  {meta.get(r['video'], {}).get('title', '')[:60]}")
    lag_note()


def cmd_video(a):
    meta = video_meta([a.video_id]).get(a.video_id)
    if not meta:
        sys.exit(f"video {a.video_id} not found on this channel")
    pub = dt.date.fromisoformat(meta["published"])
    s, e = pub, min(today() - dt.timedelta(days=2), pub + dt.timedelta(days=a.days - 1))
    if e < s:
        sys.exit(f"Video published {pub}: API data starts 2-3 days later. Use Studio's real-time panel until then.")
    f = f"video=={a.video_id}"
    tot = (query(startDate=str(s), endDate=str(e), metrics=METRICS, filters=f) or [{}])[0]
    print(f"{meta['title']}\n  đăng {pub}, dài {mmss(meta['duration'])}, {meta['privacy']}; dữ liệu {s} → {e}")
    print(f"  {n(tot.get('views'))} view, {n(float(tot.get('estimatedMinutesWatched') or 0) / 60)} giờ xem, AVD "
          f"{mmss(tot.get('averageViewDuration'))} ({float(tot.get('averageViewPercentage') or 0):.0f}%), "
          f"+{tot.get('subscribersGained', 0)} sub, {tot.get('likes', 0)} like, {tot.get('comments', 0)} bình luận")
    days = query(startDate=str(s), endDate=str(e), metrics="views,averageViewPercentage", dimensions="day", filters=f, sort="day")
    if days:
        print("  theo ngày: " + "  ".join(f"N{(dt.date.fromisoformat(r['day']) - pub).days + 1}:{n(r['views'])}" for r in days[:14]))
    src = query(startDate=str(s), endDate=str(e), metrics="views,estimatedMinutesWatched,averageViewDuration",
                dimensions="insightTrafficSourceType", filters=f, sort="-views")
    total = sum(float(r["views"]) for r in src) or 1
    reach = load_reach(combined=True)
    print("  nguồn traffic:" + ("" if reach else "  (chạy `reach setup` để có impressions/CTR theo nguồn)"))
    for r in src[:8]:
        print(f"    {SOURCES.get(r['insightTrafficSourceType'], r['insightTrafficSourceType']):<22} {n(r['views']):>7} "
              f"({float(r['views']) / total * 100:4.1f}%)  AVD {mmss(r['averageViewDuration'])}")
    if reach:
        print_reach_by_source(reach, a.video_id, s, e)
    dev = query(startDate=str(s), endDate=str(e), metrics="views", dimensions="deviceType", filters=f, sort="-views")
    if dev:
        dt_ = sum(float(r["views"]) for r in dev) or 1
        print("  thiết bị: " + ", ".join(f"{r['deviceType'].lower()} {float(r['views']) / dt_ * 100:.0f}%" for r in dev))
    if a.retention:
        ret = query(startDate=str(s), endDate=str(e), metrics="audienceWatchRatio,relativeRetentionPerformance",
                    dimensions="elapsedVideoTimeRatio", filters=f, sort="elapsedVideoTimeRatio")
        if not ret:
            print("  no retention data yet (needs enough views)")
        else:
            with open(a.retention, "w", newline="", encoding="utf-8") as fh:
                w = csv.writer(fh)
                w.writerow(["position_percent", "audience_watch_ratio_percent", "relative_retention"])
                for r in ret:
                    w.writerow([round(float(r["elapsedVideoTimeRatio"]) * 100, 1),
                                round(float(r["audienceWatchRatio"]) * 100, 1), r["relativeRetentionPerformance"]])
            at30 = next((float(r["audienceWatchRatio"]) for r in ret
                         if float(r["elapsedVideoTimeRatio"]) * meta["duration"] >= 30), None)
            print(f"  retention -> {a.retention} ({len(ret)} điểm" + (f"; còn {at30 * 100:.0f}% ở giây 30" if at30 else "")
                  + f"). Next: python3 ../yt-retention/retention.py {a.retention} --transcript <file>.srt")
    lag_note()


def cmd_ypp(a):
    st = svc("youtube", "v3").channels().list(part="statistics", mine=True).execute()["items"][0]["statistics"]
    subs = int(st.get("subscriberCount") or 0)
    s365, e = span(365)
    s90, _ = span(90)
    hours, shorts, note = None, None, ""
    try:
        r = query(startDate=str(s365), endDate=str(e), metrics="estimatedMinutesWatched", dimensions="creatorContentType")
        hours = sum(float(x["estimatedMinutesWatched"]) for x in r if x["creatorContentType"] in ("VIDEO_ON_DEMAND", "LIVE_STREAM")) / 60
        r = query(startDate=str(s90), endDate=str(e), metrics="views", dimensions="creatorContentType")
        shorts = sum(float(x["views"]) for x in r if x["creatorContentType"] == "SHORTS")
    except SystemExit:
        r = (query(startDate=str(s365), endDate=str(e), metrics="estimatedMinutesWatched") or [{}])[0]
        hours = float(r.get("estimatedMinutesWatched") or 0) / 60
        note = " (gồm cả Shorts: API không tách được, số thật thấp hơn)"
    print(f"Tiến độ YouTube Partner Program (số ước tính từ API; Studio > Kiếm tiền là số chính thức)")
    print(f"  subscriber: {subs:,}".replace(",", "."))
    print(f"  giờ xem video dài, 365 ngày: {hours:,.0f}{note}".replace(",", "."))
    if shorts is not None:
        print(f"  view Shorts, 90 ngày: {shorts:,.0f}".replace(",", "."))
    for label, t in (("Hiện tại (đầy đủ: quảng cáo + Premium)", YPP_NOW),
                     (f"Kênh đăng ký mới từ {YPP_2027['from']}", YPP_2027)):
        ok_h = hours >= t["hours"]
        ok_s = shorts is not None and shorts >= t["shorts"]
        print(f"  {label}: sub {subs}/{t['subs']} {'✓' if subs >= t['subs'] else '✗'}; "
              f"giờ {hours:,.0f}/{t['hours']:,} {'✓' if ok_h else '✗'}".replace(",", ".")
              + (f" hoặc Shorts {shorts / 1e6:.1f}M/{t['shorts'] / 1e6:.0f}M {'✓' if ok_s else '✗'}" if shorts is not None else ""))
    t = YPP_EXPANDED
    print(f"  Mức mở rộng (fan funding, không chia quảng cáo): {t['subs']} sub + {t['uploads90']} video công khai/90 ngày "
          f"+ {t['hours']:,} giờ hoặc {t['shorts'] / 1e6:.0f}M view Shorts".replace(",", "."))
    print("  'Qualified' chỉ tính video công khai; video riêng tư/không công khai/đã xóa và Shorts không tính vào giờ xem.")


# ---------------------------------------------------------------- reach (Reporting API)

def cmd_reach(a):
    if a.what == "setup":
        rep = svc("youtubereporting", "v1")
        try:
            have = {j["reportTypeId"]: j for j in rep.jobs().list().execute().get("jobs", [])}
            for rid, name in REACH_TYPES.items():
                if rid in have:
                    print(f"  job exists: {rid} (since {have[rid].get('createTime', '?')[:10]})")
                else:
                    j = rep.jobs().create(body={"reportTypeId": rid, "name": name}).execute()
                    print(f"  created job {rid}: {j['id']}")
        except Exception as e:
            api_error(e)
        print("YouTube generates the first files in about 48 hours, with up to 30 days of history. "
              "Then run: analytics.py reach fetch")
    elif a.what == "fetch":
        from googleapiclient.http import MediaIoBaseDownload
        rep = svc("youtubereporting", "v1")
        os.makedirs(REACH_DIR, exist_ok=True)
        got = 0
        try:
            jobs = {j["reportTypeId"]: j["id"] for j in rep.jobs().list().execute().get("jobs", [])}
            if not any(r in jobs for r in REACH_TYPES):
                sys.exit("No reach jobs yet. Run: analytics.py reach setup")
            for rid in REACH_TYPES:
                if rid not in jobs:
                    continue
                req, token = rep.jobs().reports().list(jobId=jobs[rid]), None
                while True:
                    resp = rep.jobs().reports().list(jobId=jobs[rid], pageToken=token).execute() if token else req.execute()
                    for r in resp.get("reports", []):
                        path = os.path.join(REACH_DIR, f"{rid}_{r['startTime'][:10]}_{r['id']}.csv")
                        if os.path.exists(path):
                            continue
                        dl = rep.media().download_media(resourceName="")
                        dl.uri = r["downloadUrl"]
                        buf = io.BytesIO()
                        d = MediaIoBaseDownload(buf, dl)
                        done = False
                        while not done:
                            _, done = d.next_chunk()
                        with open(path, "wb") as fh:
                            fh.write(buf.getvalue())
                        got += 1
                    token = resp.get("nextPageToken")
                    if not token:
                        break
        except SystemExit:
            raise
        except Exception as e:
            api_error(e)
        files = glob.glob(os.path.join(REACH_DIR, "*.csv"))
        print(f"Downloaded {got} new report file(s); {len(files)} in {REACH_DIR}"
              + ("" if files else ". None ready yet: files appear ~48 h after `reach setup`."))
    else:
        reach = load_reach(combined=True) or load_reach()
        if not reach:
            sys.exit("No reach data. Run: analytics.py reach setup (once), wait ~48 h, then reach fetch")
        dates = sorted({r["date"] for r in reach})
        s, e = dt.date.fromisoformat(dates[0]), dt.date.fromisoformat(dates[-1])
        imp, ctr = reach_sum(load_reach(), a.what, s, e)
        print(f"{a.what}: {n(imp)} impressions, CTR {ctr:.1f}%  ({s} → {e})")
        if load_reach(combined=True):
            print_reach_by_source(load_reach(combined=True), a.what, s, e)
        if imp < 500:
            print("  Dưới 500 impressions thì CTR còn dao động mạnh, chưa đáng tin (yt-diagnose).")


def load_reach(combined=False):
    rid = "channel_reach_combined_a1" if combined else "channel_reach_basic_a1"
    rows, seen = [], set()
    for p in sorted(glob.glob(os.path.join(REACH_DIR, rid + "_*.csv"))):
        with open(p, encoding="utf-8", newline="") as fh:
            for r in csv.DictReader(fh):
                k = tuple(r.get(c) for c in ("date", "video_id", "traffic_source_type", "device_type",
                                               "operating_system", "country_code", "subscribed_status", "playback_location_type"))
                if k in seen:          # backfilled reports can repeat a day; keep the first
                    continue
                seen.add(k)
                d = r.get("date", "")
                r["date"] = f"{d[:4]}-{d[4:6]}-{d[6:8]}" if len(d) == 8 else d
                rows.append(r)
    return rows


def reach_sum(rows, vid, s, e):
    imp = clicks = 0.0
    for r in rows:
        if r.get("video_id") != vid or not (str(s) <= r["date"] <= str(e)):
            continue
        i = float(r.get("video_thumbnail_impressions") or 0)
        imp += i
        clicks += i * float(r.get("video_thumbnail_impressions_ctr") or 0)
    ctr = clicks / imp if imp else 0.0
    return imp, (ctr * 100 if ctr <= 1 else ctr)


def print_reach_by_source(rows, vid, s, e):
    agg = {}
    for r in rows:
        if r.get("video_id") != vid or not (str(s) <= r["date"] <= str(e)):
            continue
        k = REACH_SOURCES.get(r.get("traffic_source_type"), r.get("traffic_source_type"))
        i = float(r.get("video_thumbnail_impressions") or 0)
        a = agg.setdefault(k, [0.0, 0.0])
        a[0] += i
        a[1] += i * float(r.get("video_thumbnail_impressions_ctr") or 0)
    if not agg:
        return
    print("  impressions / CTR theo nguồn (Reporting API):")
    for k, (i, c) in sorted(agg.items(), key=lambda x: -x[1][0])[:6]:
        ctr = c / i if i else 0
        print(f"    {k:<22} {n(i):>7} imp  CTR {ctr * 100 if ctr <= 1 else ctr:.1f}%")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("auth").set_defaults(fn=cmd_auth)
    s = sub.add_parser("channel"); s.add_argument("--days", type=int, default=28); s.set_defaults(fn=cmd_channel)
    s = sub.add_parser("videos"); s.add_argument("--days", type=int, default=28); s.add_argument("--top", type=int, default=20)
    s.set_defaults(fn=cmd_videos)
    s = sub.add_parser("video"); s.add_argument("video_id"); s.add_argument("--days", type=int, default=28)
    s.add_argument("--retention", metavar="CSV", help="write the retention curve for yt-retention")
    s.set_defaults(fn=cmd_video)
    sub.add_parser("ypp").set_defaults(fn=cmd_ypp)
    s = sub.add_parser("reach"); s.add_argument("what", help="setup | fetch | VIDEO_ID"); s.set_defaults(fn=cmd_reach)
    a = p.parse_args()
    ensure_libs()
    a.fn(a)


if __name__ == "__main__":
    main()
