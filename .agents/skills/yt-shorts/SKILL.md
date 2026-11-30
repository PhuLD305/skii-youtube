---
name: yt-shorts
description: >-
  Tìm các đoạn trong một video DÀI có thể đứng riêng thành Shorts, viết câu mở mới, và cắt file dọc
  9:16. Dùng cho "cắt thành shorts", "clip video này", "tái sử dụng video dài". Làm Short mới từ
  ảnh/giọng đọc: yt-assemble --size 1080x1920. / Shorts from a long video.
---

# yt-shorts

A Short cut out of a long video is not a clip of the best moment. It is a moment that **survives
without the video around it**, which is a much smaller set.

## Picking

Read the transcript and find spans of 20-55 seconds where all three are true:

1. It opens on a complete thought. If the first sentence needs the previous minute, it is not a Short.
2. There is a turn in it - a claim, then something that complicates or proves it.
3. It ends on a line, not a trail-off.

Rank the candidates and show the user the top five with their timecodes and first line, so they can
reject one without reading the whole transcript.

## Writing each one

- **A NEW first line.** The long video's line assumes context this viewer does not have. Write the
  replacement and run it through `../yt-script/hookscore.py`.
- **On-screen text for the first two seconds**, different words from the spoken line.
- **A loop point**: what the last line sets up so the first line answers it.
- Vertical framing note - what gets cropped out of a 16:9 frame and whether that matters.

## Cutting them
Once the user has picked, `make_shorts.py` makes the files:

```bash
python3 make_shorts.py video.mp4 --spans "00:42-01:20=cat-fall,03:05-03:50" --srt transcript.srt
python3 make_shorts.py video.mp4 --spans-file picks.json --mode fit
```

Each span becomes a 1080x1920 mp4 in `shorts_output/` with loudness normalised to -14 LUFS, plus a
`.srt` shifted so 0:00 is the first frame of the clip. `--mode crop` (default) takes a 9:16 slice,
`--focus 0..1` moves it left to right; `--mode fit` keeps the whole frame over a blurred copy, which is
right for screen recordings and charts. Captions are exported, not burned in, because common ffmpeg
builds (including the Homebrew one) ship without `drawtext`/`subtitles`.

Show the user the planned list (`--dry-run`) before cutting, and check the first frame of each.

## The gate

Nothing here publishes. This skill writes; publishing goes through `yt-policy` then `yt-upload`, never from here. Every output ends in a block the user
copies, and the last line of every run is the question: **ship it, or change it?**
