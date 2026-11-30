---
name: yt-package
description: >-
  Viết và kiểm tiêu đề + chữ trên thumbnail như MỘT cặp cho một video: bị cắt chữ, trùng lặp, mơ hồ.
  Dùng cho "ý tưởng tiêu đề", "đặt tên video", "chữ trên thumbnail", "CTR thấp". Dựng ảnh thumbnail:
  yt-thumbnail. Mô tả và tag: yt-seo. / Title + thumbnail text as one unit.
---

# yt-package

The title and the thumbnail are ONE unit. Writing them separately is why most packaging fails: the
thumbnail repeats the title, and half the click surface says the same thing twice.

```bash
python3 title.py --title "..." --thumb "AI RAN IT"
python3 title.py titles.txt            # one per line, ranked
```

## Before you write

1. Read `voice.md` in the project root (the workspace root, next to `channel.md`); also read `channel.md` if it exists (niche, audience, channel name, test log). That is the user's voice profile: how they talk
   on camera, the words they never use, who they are talking to, what they will not claim. If it
   does not exist, ask for **three of their own videos**, read or transcribe them, infer the voice,
   and write the file. A script in the wrong voice is worse than no script, because they have to
   read it out loud.
2. Never invent a number, a result or a source. If a figure would strengthen it and you do not have
   one, ask for it or write the line without it.

## Rules the tool enforces, and why

- **60 characters** is where desktop search truncates, **40** is a mobile home feed. Both are
  reported because they fail differently: a desktop cut loses the tail, a mobile cut can lose the
  subject.
- **The thumbnail must not repeat the title.** Different words, same promise.
- **Three words maximum on the thumbnail.** At feed size a fourth word is a grey smear.
- **A number, a name or a date** beats every adjective available to you.
- **Two all-caps words is the ceiling** before a title reads as spam.

## Write ten, keep two

Generate ten titles, run them all through `title.py`, show the user the top three with their scores
and the specific issue on each. For the winner, write the thumbnail brief: the expression, the
framing, the three words, and what the background has to do to hold contrast at feed size.

## Language

`title.py` handles English, Vietnamese and mixed titles. Lengths are counted after Unicode NFC
normalisation, and Vietnamese filler syllables (và, của, là, bạn...) are ignored when it checks
whether the thumbnail repeats the title. Vietnamese syllables count as words on the thumbnail, so
"BẠN NHẠY CẢM" is three.

## The gate

Nothing here publishes. This skill writes; publishing goes through `yt-policy` then `yt-upload`, never from here. Every output ends in a block the user
copies, and the last line of every run is the question: **ship it, or change it?**
