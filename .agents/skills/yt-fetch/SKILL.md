---
name: yt-fetch
description: >-
  Lấy transcript .srt, danh sách video kèm view của một kênh, hoặc tải video CỦA BẠN từ một link
  YouTube, bằng yt-dlp, không cần key. Dùng cho "lấy phụ đề video này", "lấy 30 video gần nhất của
  kênh", "tải video của tôi về", "tải video của chính mình từ YouTube", "download video", hoặc khi
  skill khác cần file .srt/collected.json. Chưa đăng lên YouTube: yt-transcribe. / Fetch transcripts
  and channel listings.
---
# yt-fetch

Most skills in this pack start from a file: `yt-chapters`, `yt-edit`, `yt-retention` and
`yt-shorts` need a transcript `.srt`, `yt-viral` needs a `collected.json`, `yt-edit` and
`yt-shorts` need the video itself. This skill turns a link into those files.

```bash
python3 fetch.py transcript "https://youtu.be/VIDEO_ID" --lang vi,en --out work/
python3 fetch.py channel "https://www.youtube.com/@handle" --limit 30 --out collected.json
python3 fetch.py download "https://youtu.be/VIDEO_ID" --height 1080 --out work/
```

Needs `yt-dlp` (`brew install yt-dlp`, or `pip install 'yt-dlp[default]'`). It is found on PATH,
then through `uvx yt-dlp`, then as a Python module. No account, no key.

## transcript

Writes `<id>.<lang>.srt` for the first language in `--lang` that exists (default `vi,en`). Both
manually uploaded captions and YouTube's auto-captions work.

- It rebuilds the file from YouTube's `json3` captions. The ordinary auto-caption srt repeats each
  line two or three times as it scrolls, and `yt-edit/deadair.py` would read every one of them as
  a retake.
- Auto-captions mis-hear names, brand words and numbers, Vietnamese more than English. Read the
  file before quoting from it or cutting on it.
- No captions at all: say so and ask for a Whisper transcript. Do not invent timings.

## channel

Writes the JSON `yt-viral/swipe.py` reads. Public listing only. Needs 4 or more videos per channel
for the median to mean anything; pull 30. If a video has no view count it is stored as 0 and the
tool says so, because a 0 poisons that channel's median.

Read, do not scrape. Public pages only, never a logged-in session or the user's cookies.

## download

For the user's OWN videos, or footage they hold a licence for. This is what `apply_edl.py` and
`make_shorts.py` cut. Do not download other creators' videos to re-upload or clip: that is a copyright
strike and a channel risk, and `yt-viral` never needs the file anyway, only the title and views.

## When it fails

- `CERTIFICATE_VERIFY_FAILED`: Python cannot find its CA bundle. `brew install yt-dlp`, or
  `pip install 'yt-dlp[default]'`.
- `HTTP 429` / "Sign in to confirm": YouTube is rate-limiting. Wait a few minutes; do not loop.
- yt-dlp breaks when YouTube changes. `yt-dlp -U` (or `brew upgrade yt-dlp`) is the first fix.

## The gate

Nothing here publishes. It fetches files and hands them to the next skill.
