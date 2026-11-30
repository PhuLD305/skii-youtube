---
name: yt-edit
description: >-
  Tìm chỗ cần cắt trong file QUAY THẬT từ transcript: khoảng lặng, "ừm", câu nói lại; xuất danh sách
  cắt và áp dụng bằng ffmpeg. Dùng cho "cắt chỗ thừa", "làm gọn video", "tôi nói vấp nhiều". Cắt theo
  timecode bạn đưa: yt-video. Dựng từ ảnh AI: yt-assemble. / Dead air and retakes from a transcript.
---

# yt-edit

An edit decision list from a timestamped transcript. It prints the cuts. You apply them.

```bash
python3 deadair.py transcript.srt              # srt, vtt or whisper json
python3 deadair.py transcript.srt --floor 0.35 --json
python3 apply_edl.py video.mp4 cuts.json       # apply the cuts: deadair.py --json > cuts.json first
```

No transcript yet? Ask for one, or produce one first - `whisper`, `faster-whisper`, or the caption
track YouTube generates on an unlisted upload all work. Do not guess at timings.

## What it finds

- **DEAD** - gaps longer than the floor, trimmed from the MIDDLE so both sides keep a breath.
  Cutting flush against speech is what makes a tightened take sound gasping.
- **FILLER** - cues that are nothing but "um", "so yeah", "basically".
- **REPEAT** - a sentence restarted. Compared against the last cue that was actually speech, not
  the literal previous cue, because most retakes have an "um" between the two attempts.

Works on English and Vietnamese transcripts (Vietnamese fillers: ừm, ờ, kiểu như, nói chung là...).
No transcript yet? `../yt-fetch/fetch.py transcript URL` gets one.

## Applying the cuts

`apply_edl.py` applies the list to the real file with ffmpeg in one re-encode pass, so each cut lands
on the exact frame. The source is never overwritten. `--dry-run` prints the segments it would keep;
`--kinds DEAD,FILLER` leaves out REPEAT cuts, which are a judgement call and worth a human look.
Always watch the result: a cut that is right on paper can still clip a breath.

## What `deadair.py` itself will not do

It does not touch media. It has no opinion about your B-roll. A 40% cut on the report is a 40% cut
of SPEECH, and if the video has a long silent demo in it that number is wrong - check the report
against the footage before you trust the runtime at the bottom.

## The gate

Nothing here publishes. This skill writes; publishing goes through `yt-policy` then `yt-upload`, never from here. Every output ends in a block the user
copies, and the last line of every run is the question: **ship it, or change it?**
