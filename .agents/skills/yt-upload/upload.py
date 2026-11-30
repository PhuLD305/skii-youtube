#!/usr/bin/env python3
"""upload.py - upload a video to YOUR YouTube channel with the official YouTube Data API v3.

    python3 upload.py auth                                  # once: opens the browser, saves a token
    python3 upload.py upload final.mp4 --meta meta.json     # prints the plan, uploads NOTHING
    python3 upload.py upload final.mp4 --meta meta.json --yes
    python3 upload.py upload final.mp4 --title "..." --privacy unlisted --yes
    python3 upload.py thumbnail VIDEO_ID thumb.jpg --yes
    python3 upload.py captions VIDEO_ID final.vi.srt --lang vi --yes
    python3 upload.py status VIDEO_ID

Without --yes every write command only prints what it would do. That is the gate: the agent shows
the plan, the user says yes, then the agent re-runs with --yes.

Default privacy is PRIVATE. --publish-at "2025-12-01T23:00:00+09:00" schedules it (stays private
until then). Credentials live in ~/.config/yt-upload/ (override: YT_UPLOAD_DIR), never in the repo.

Needs: pip install google-api-python-client google-auth-oauthlib
"""
import argparse, datetime as dt, json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_lib"))
import ytskills as Y  # shared helpers: http_get, ensure, ytdlp

CONF = os.path.expanduser(os.environ.get("YT_UPLOAD_DIR", "~/.config/yt-upload"))
SECRET = os.path.join(CONF, "client_secret.json")
TOKEN = os.path.join(CONF, "token.json")
SCOPES = ["https://www.googleapis.com/auth/youtube.upload",
          "https://www.googleapis.com/auth/youtube.force-ssl"]
PRIVACY = ("private", "unlisted", "public")


def libs():
    Y.ensure(["google-api-python-client", "google-auth-oauthlib"], __file__,
             modules=["googleapiclient", "google_auth_oauthlib"])


def creds(interactive=False):
    libs()
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow

    c = None
    if os.path.exists(TOKEN):
        c = Credentials.from_authorized_user_file(TOKEN, SCOPES)
    if c and c.valid:
        return c
    if c and c.expired and c.refresh_token:
        try:
            c.refresh(Request())
            _save(c)
            return c
        except Exception as e:  # revoked, or test-mode token older than 7 days
            print(f"Token refresh failed ({e.__class__.__name__}).", file=sys.stderr)
            c = None
    if not interactive:
        sys.exit("Not signed in (or the token expired). Run: python3 upload.py auth")
    if not os.path.exists(SECRET):
        sys.exit(f"No OAuth client file at {SECRET}.\nSee SKILL.md 'Setup' to create one, then save it there.")
    flow = InstalledAppFlow.from_client_secrets_file(SECRET, SCOPES)
    c = flow.run_local_server(port=0, prompt="consent")
    _save(c)
    return c


def _save(c):
    os.makedirs(CONF, mode=0o700, exist_ok=True)
    fd = os.open(TOKEN, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f:
        f.write(c.to_json())


def yt():
    libs()
    from googleapiclient.discovery import build
    return build("youtube", "v3", credentials=creds(), cache_discovery=False)


def api_error(e):
    try:
        from googleapiclient.errors import HttpError
    except ImportError:
        raise e
    if not isinstance(e, HttpError):
        raise e
    try:
        err = json.loads(e.content.decode())["error"]
        reason = (err.get("errors") or [{}])[0].get("reason", "")
        msg = err.get("message", "")
    except Exception:
        reason, msg = "", str(e)
    hints = {
        "quotaExceeded": "Daily API quota used up (10,000 units/day; an upload costs ~100, captions ~400, thumbnail ~50). Resets at midnight Pacific time.",
        "uploadLimitExceeded": "The channel hit YouTube's daily upload limit. Try again in 24h.",
        "forbidden": "This account cannot do that. Thumbnails need a phone-verified channel.",
        "invalidPublishAt": "--publish-at must be in the future and in ISO 8601 with a timezone.",
        "youtubeSignupRequired": "This Google account has no YouTube channel yet.",
    }
    sys.exit(f"YouTube API error {e.resp.status} {reason}: {msg}\n{hints.get(reason, '')}".rstrip())


def need_file(p):
    if not os.path.isfile(p):
        sys.exit(f"no such file: {p}")


# ---------------------------------------------------------------- commands

def cmd_auth(args):
    c = creds(interactive=True)
    from googleapiclient.discovery import build
    me = build("youtube", "v3", credentials=c, cache_discovery=False).channels().list(
        part="snippet", mine=True).execute()
    items = me.get("items") or []
    name = items[0]["snippet"]["title"] if items else "(no channel on this account)"
    print(f"Signed in. Channel: {name}. Token saved to {TOKEN}")


def load_meta(args):
    m = {}
    if args.meta:
        need_file(args.meta)
        with open(args.meta, encoding="utf-8") as f:
            m = json.load(f)
    for k in ("title", "description", "privacy", "category", "language", "publish_at",
              "thumbnail", "captions", "playlist"):
        v = getattr(args, k, None)
        if v is not None:
            m[k] = v
    if args.tags is not None:
        m["tags"] = [t.strip() for t in args.tags.split(",") if t.strip()]
    if args.desc_file:
        need_file(args.desc_file)
        with open(args.desc_file, encoding="utf-8") as f:
            m["description"] = f.read()
    if args.kids:
        m["made_for_kids"] = True
    if getattr(args, "ai", None):
        m["ai_content"] = args.ai == "yes"
    if getattr(args, "paid", False):
        m["paid_promotion"] = True
    m.setdefault("privacy", "private")
    m.setdefault("category", "22")
    m.setdefault("made_for_kids", False)
    return m


def validate(m):
    errs = []
    t = m.get("title", "")
    if not t.strip():
        errs.append("title is required")
    if len(t) > 100:
        errs.append(f"title is {len(t)} chars (max 100)")
    if "<" in t or ">" in t:
        errs.append("title cannot contain < or >")
    d = m.get("description", "")
    if len(d.encode("utf-8")) > 5000:
        errs.append(f"description is {len(d.encode('utf-8'))} bytes (max 5000)")
    if "<" in d or ">" in d:
        errs.append("description cannot contain < or >")
    tags = m.get("tags", [])
    if sum(len(x) + (2 if " " in x else 0) for x in tags) + max(len(tags) - 1, 0) > 500:
        errs.append("tags total over 500 chars")
    if m["privacy"] not in PRIVACY:
        errs.append(f"privacy must be one of {PRIVACY}")
    if m.get("publish_at"):
        try:
            when = dt.datetime.fromisoformat(m["publish_at"].replace("Z", "+00:00"))
        except ValueError:
            errs.append("publish_at must be ISO 8601, e.g. 2025-12-01T23:00:00+09:00")
        else:
            if when.tzinfo is None:
                errs.append("publish_at needs a timezone, e.g. +07:00")
            elif when <= dt.datetime.now(dt.timezone.utc):
                errs.append("publish_at is in the past")
            if m["privacy"] != "private":
                errs.append("publish_at only works with privacy=private (YouTube flips it to public at that time)")
    if m.get("ai_content") is None:
        errs.append('ai_content must be set: true if realistic AI/altered people, events or places appear '
                    '(YouTube "altered or synthetic content"), false otherwise. Run yt-policy if unsure.')
    locs = m.get("localizations") or {}
    if locs and not m.get("language"):
        errs.append("localizations need 'language' (the video's own language) to be set")
    for lang, loc in locs.items():
        if not (loc.get("title") or "").strip():
            errs.append(f"localizations.{lang}: title missing")
        elif len(loc["title"]) > 100:
            errs.append(f"localizations.{lang}: title is {len(loc['title'])} chars (max 100)")
        if len((loc.get("description") or "").encode("utf-8")) > 5000:
            errs.append(f"localizations.{lang}: description over 5000 bytes")
        if lang == m.get("language"):
            errs.append(f"localizations.{lang}: same as the video's own language")
    for k in ("thumbnail", "captions"):
        if m.get(k) and not os.path.isfile(m[k]):
            errs.append(f"{k} file not found: {m[k]}")
    if m.get("thumbnail"):
        if os.path.isfile(m["thumbnail"]) and os.path.getsize(m["thumbnail"]) > 50 * 1024 * 1024:
            errs.append("thumbnail is over 50 MB (thumbnails.set limit)")
        if not m["thumbnail"].lower().endswith((".jpg", ".jpeg", ".png")):
            errs.append("thumbnail must be JPEG or PNG for the API")
    return errs


def cmd_upload(args):
    need_file(args.video)
    m = load_meta(args)
    errs = validate(m)
    size = os.path.getsize(args.video) / 1e6
    print("Upload plan")
    print(f"  file:        {args.video} ({size:.1f} MB)")
    print(f"  title:       {m.get('title', '')}")
    desc = m.get("description", "")
    print(f"  description: {len(desc)} chars" + (f" | {desc.splitlines()[0][:70]}" if desc else ""))
    print(f"  tags:        {', '.join(m.get('tags', [])) or '-'}")
    print(f"  privacy:     {m['privacy']}" + (f", goes public at {m['publish_at']}" if m.get("publish_at") else ""))
    print(f"  category:    {m['category']}   made for kids: {m['made_for_kids']}   language: {m.get('language', '-')}")
    print(f"  AI content:  {m.get('ai_content')}   paid promotion: {bool(m.get('paid_promotion'))}")
    if m.get("localizations"):
        print(f"  localized:   {', '.join(sorted(m['localizations']))}")
    extra = m.get("extra_captions") or {}
    for k in ("thumbnail", "captions", "playlist"):
        if m.get(k):
            print(f"  {k + ':':12} {m[k]}")
    for lang, path in extra.items():
        print(f"  captions {lang}: {path}")
        if not os.path.isfile(path):
            errs.append(f"extra_captions.{lang}: file not found: {path}")
    if errs:
        sys.exit("Cannot upload:\n  - " + "\n  - ".join(errs))
    if not args.yes:
        print("\nNothing uploaded. Show this plan to the user; re-run with --yes once they approve.")
        return

    libs()
    from googleapiclient.http import MediaFileUpload
    body = {
        "snippet": {"title": m["title"], "description": desc, "tags": m.get("tags", []),
                    "categoryId": str(m["category"])},
        "status": {"privacyStatus": m["privacy"], "selfDeclaredMadeForKids": bool(m["made_for_kids"]),
                   "embeddable": True},
    }
    if m.get("language"):
        body["snippet"]["defaultLanguage"] = m["language"]
        body["snippet"]["defaultAudioLanguage"] = m["language"]
    if m.get("publish_at"):
        body["status"]["publishAt"] = m["publish_at"]
    body["status"]["containsSyntheticMedia"] = bool(m["ai_content"])
    parts = ["snippet", "status"]
    if m.get("paid_promotion") is not None:
        body["paidProductPlacementDetails"] = {"hasPaidProductPlacement": bool(m["paid_promotion"])}
        parts.append("paidProductPlacementDetails")
    if m.get("localizations"):
        body["localizations"] = {k: {"title": v["title"], "description": v.get("description", "")}
                                 for k, v in m["localizations"].items()}
        parts.append("localizations")

    client = yt()
    media = MediaFileUpload(args.video, chunksize=8 * 1024 * 1024, resumable=True)
    req = client.videos().insert(part=",".join(parts), body=body, media_body=media)
    resp, last, retries = None, -10, 0
    try:
        while resp is None:
            try:
                status, resp = req.next_chunk()
                retries = 0
            except (ConnectionError, TimeoutError, OSError) as e:
                retries += 1
                if retries > 5:
                    sys.exit(f"Network failed 5 times in a row ({e}). Nothing published; re-run to start over.")
                continue
            if status:
                pct = int(status.progress() * 100)
                if pct >= last + 10:
                    print(f"  uploading {pct}%", flush=True)
                    last = pct
    except Exception as e:
        api_error(e)

    vid = resp["id"]
    print(f"Uploaded: https://youtu.be/{vid}  (privacy: {resp['status']['privacyStatus']})")
    if m.get("thumbnail"):
        _thumb(client, vid, m["thumbnail"])
    if m.get("captions"):
        _captions(client, vid, m["captions"], m.get("language") or "vi", args.caption_name)
    for lang, path in (m.get("extra_captions") or {}).items():
        _captions(client, vid, path, lang, args.caption_name)
    if m.get("playlist"):
        _playlist(client, vid, m["playlist"])
    print(f"Studio: https://studio.youtube.com/video/{vid}/edit")


def _thumb(client, vid, path):
    from googleapiclient.http import MediaFileUpload
    try:
        client.thumbnails().set(videoId=vid, media_body=MediaFileUpload(path)).execute()
        print(f"Thumbnail set: {path}")
    except Exception as e:
        print("Thumbnail FAILED (video is uploaded):", file=sys.stderr)
        try:
            api_error(e)
        except SystemExit as s:
            print(s, file=sys.stderr)


def _captions(client, vid, path, lang, name):
    from googleapiclient.http import MediaFileUpload
    try:
        client.captions().insert(
            part="snippet", body={"snippet": {"videoId": vid, "language": lang, "name": name or "",
                                              "isDraft": False}},
            media_body=MediaFileUpload(path, mimetype="application/octet-stream")).execute()
        print(f"Captions added ({lang}): {path}")
    except Exception as e:
        print("Captions FAILED (video is uploaded):", file=sys.stderr)
        try:
            api_error(e)
        except SystemExit as s:
            print(s, file=sys.stderr)


def _playlist(client, vid, pl):
    try:
        client.playlistItems().insert(part="snippet", body={"snippet": {
            "playlistId": pl, "resourceId": {"kind": "youtube#video", "videoId": vid}}}).execute()
        print(f"Added to playlist {pl}")
    except Exception as e:
        print("Playlist add FAILED (video is uploaded):", file=sys.stderr)
        try:
            api_error(e)
        except SystemExit as s:
            print(s, file=sys.stderr)


def cmd_thumbnail(args):
    need_file(args.image)
    print(f"Set thumbnail of {args.video_id} to {args.image}")
    if not args.yes:
        print("Nothing changed. Re-run with --yes once the user approves.")
        return
    _thumb(yt(), args.video_id, args.image)


def cmd_captions(args):
    need_file(args.srt)
    print(f"Add {args.lang} captions to {args.video_id} from {args.srt}")
    if not args.yes:
        print("Nothing changed. Re-run with --yes once the user approves.")
        return
    _captions(yt(), args.video_id, args.srt, args.lang, args.caption_name)


def cmd_localize(args):
    """Add or replace translated titles/descriptions on an uploaded video. videos.update replaces
    the whole snippet, so the current snippet is read first and sent back unchanged."""
    need_file(args.file)
    with open(args.file, encoding="utf-8") as f:
        data = json.load(f)
    locs = data.get("localizations", data)
    if not isinstance(locs, dict) or not locs:
        sys.exit('file must be {"en": {"title": "...", "description": "..."}, ...} or meta.json with "localizations"')
    print(f"Set localized title/description on {args.video_id}: {', '.join(sorted(locs))}")
    for lang, loc in locs.items():
        print(f"  {lang}: {loc.get('title', '')[:80]}")
        if len(loc.get("title", "")) > 100:
            sys.exit(f"  {lang}: title over 100 chars")
    if not args.yes:
        print("Nothing changed. Re-run with --yes once the user approves.")
        return
    client = yt()
    try:
        cur = client.videos().list(part="snippet,localizations", id=args.video_id).execute()["items"]
    except Exception as e:
        api_error(e)
    if not cur:
        sys.exit(f"video {args.video_id} not found on this account")
    sn = cur[0]["snippet"]
    if not sn.get("defaultLanguage"):
        if not args.language:
            sys.exit("This video has no default language set. Pass --language vi (its spoken language).")
        sn["defaultLanguage"] = args.language
    merged = dict(cur[0].get("localizations") or {})
    merged.update({k: {"title": v["title"], "description": v.get("description", "")} for k, v in locs.items()})
    body = {"id": args.video_id, "localizations": merged,
            "snippet": {k: sn[k] for k in ("title", "description", "categoryId", "tags", "defaultLanguage",
                                           "defaultAudioLanguage") if k in sn}}
    try:
        client.videos().update(part="snippet,localizations", body=body).execute()
    except Exception as e:
        api_error(e)
    print(f"Done: {len(merged)} localization(s) on https://youtu.be/{args.video_id}")


def cmd_status(args):
    try:
        r = yt().videos().list(part="snippet,status,processingDetails,statistics",
                               id=args.video_id).execute()
    except Exception as e:
        api_error(e)
    items = r.get("items") or []
    if not items:
        sys.exit(f"No video {args.video_id} on this account (or it was deleted).")
    v = items[0]
    st, pd = v["status"], v.get("processingDetails", {})
    print(f"{v['snippet']['title']}")
    print(f"  privacy: {st['privacyStatus']}  upload: {st.get('uploadStatus')}"
          f"  processing: {pd.get('processingStatus', '-')}"
          + (f"  publishAt: {st['publishAt']}" if st.get("publishAt") else ""))
    if st.get("rejectionReason") or st.get("failureReason"):
        print(f"  PROBLEM: {st.get('rejectionReason') or st.get('failureReason')}")
    s = v.get("statistics", {})
    print(f"  views: {s.get('viewCount', 0)}  likes: {s.get('likeCount', 0)}  comments: {s.get('commentCount', 0)}")


# ---------------------------------------------------------------- cli

def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("auth", help="sign in once (opens a browser)").set_defaults(fn=cmd_auth)

    s = sub.add_parser("upload", help="upload a video (plan only, unless --yes)")
    s.add_argument("video")
    s.add_argument("--meta", help="JSON file with title, description, tags, ... (see SKILL.md)")
    s.add_argument("--title")
    s.add_argument("--description")
    s.add_argument("--desc-file", help="read the description from a text file")
    s.add_argument("--tags", help="comma separated")
    s.add_argument("--privacy", choices=PRIVACY)
    s.add_argument("--publish-at", dest="publish_at", help="ISO 8601 with timezone; needs private")
    s.add_argument("--category", help="category id (22 People & Blogs, 27 Education, 28 Sci & Tech, 24 Entertainment)")
    s.add_argument("--language", help="e.g. vi, en, ja")
    s.add_argument("--kids", action="store_true", help="declare the video made for kids")
    s.add_argument("--ai", choices=["yes", "no"], help="realistic AI/altered content (sets status.containsSyntheticMedia)")
    s.add_argument("--paid", action="store_true", help="contains paid promotion (sponsor, paid product placement)")
    s.add_argument("--thumbnail")
    s.add_argument("--captions", help=".srt to add as captions")
    s.add_argument("--caption-name", default="")
    s.add_argument("--playlist", help="playlist id to add the video to")
    s.add_argument("--yes", action="store_true", help="actually upload")
    s.set_defaults(fn=cmd_upload)

    s = sub.add_parser("thumbnail", help="set a thumbnail on an uploaded video")
    s.add_argument("video_id")
    s.add_argument("image")
    s.add_argument("--yes", action="store_true")
    s.set_defaults(fn=cmd_thumbnail)

    s = sub.add_parser("captions", help="add an .srt as captions")
    s.add_argument("video_id")
    s.add_argument("srt")
    s.add_argument("--lang", default="vi")
    s.add_argument("--caption-name", default="")
    s.add_argument("--yes", action="store_true")
    s.set_defaults(fn=cmd_captions)

    s = sub.add_parser("localize", help="add translated titles/descriptions to an uploaded video")
    s.add_argument("video_id")
    s.add_argument("file", help='{"en": {"title": ..., "description": ...}} (yt-localize writes it)')
    s.add_argument("--language", help="the video's own language, if not set yet (e.g. vi)")
    s.add_argument("--yes", action="store_true")
    s.set_defaults(fn=cmd_localize)

    s = sub.add_parser("status", help="privacy, processing state, views")
    s.add_argument("video_id")
    s.set_defaults(fn=cmd_status)

    args = p.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
