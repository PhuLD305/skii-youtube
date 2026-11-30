---
name: yt-chapters
description: >-
  Tạo chapters (mốc thời gian chương) cho mô tả video từ transcript, kiểm theo luật của YouTube để
  chúng hiện ra. Dùng cho "thêm chapters", "timestamps", "chia chương", "mốc thời gian". / YouTube
  chapters from a transcript.
---

# yt-chapters

```bash
python3 chapters.py transcript.srt --target 8
```

## The rules, which are not optional

A chapter list that breaks any of these silently does not become chapters at all - the block just
sits in the description doing nothing:

- The first entry must be **00:00**.
- There must be **at least three**.
- Each must be **at least 10 seconds** long.

The tool checks all three and tells you when a list is invalid rather than letting you paste it.

## Retitle every line

`chapters.py` finds the BOUNDARIES well - it scores the pauses you actually took by how much the
vocabulary shifts across them. The titles it emits are the topic words, and they are a draft. A
chapter called "Thumbnails Titles Packaging" is a placeholder. Rewrite each one as the promise of
that section, in the user's voice, three to five words.

Chapters are also a retention diagnostic: if a section cannot be named in five words, it is two
sections or it is filler.

## Language

Boundaries work on English and Vietnamese transcripts. For Vietnamese the draft title is the most
frequent two-syllable phrase in the section (for example "Thức ăn"), which is a better placeholder
than one syllable but still a draft. Get the transcript from `../yt-fetch/fetch.py transcript URL`.

## The gate

Nothing here publishes. This skill writes; publishing goes through `yt-policy` then `yt-upload`, never from here. Every output ends in a block the user
copies, and the last line of every run is the question: **ship it, or change it?**
