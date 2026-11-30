---
name: yt-script
description: >-
  Viết kịch bản video từ một ý tưởng: 5 hook theo 21 công thức có chấm điểm, rồi kịch bản đầy đủ có
  đánh dấu nhịp giữ chân và [ON SCREEN]. Dùng cho "viết kịch bản", "viết hook", "câu mở đầu", "video
  tới nói gì". Video dựa trên dữ kiện: đọc thêm yt-research và skill chủ đề. / Write a script with
  scored hooks.
---

# yt-script

One idea into a script somebody finishes.

Two tools live in this folder and both actually run. Use them. Do not eyeball the hook.

```bash
python3 hookscore.py hooks.txt              # rank your hook options
python3 hookscore.py --hook "one line"      # score a single one
```

## Before you write

1. Read `voice.md` in the project root (the workspace root, next to `channel.md`); also read `channel.md` if it exists (niche, audience, channel name, test log). That is the user's voice profile: how they talk
   on camera, the words they never use, who they are talking to, what they will not claim. If it
   does not exist, ask for **three of their own videos**, read or transcribe them, infer the voice,
   and write the file. A script in the wrong voice is worse than no script, because they have to
   read it out loud.
2. Fact-based video (history, economics, geography, science/tech): read `yt-research` and the topic
   skill (`yt-history`, `yt-economics`, `yt-geography`, `yt-science`) before writing, and run
   `yt-research/claims.py` on the draft. Narration for a TTS voice: `yt-voice prep` after the script.
3. Never invent a number, a result or a source. If a figure would strengthen it and you do not have
   one, ask for it or write the line without it.

## The shape

**The first 15 seconds is the whole job.** It does three things or the video leaks: confirm the
click the title promised, open a question the viewer cannot close, and prove the payoff exists.

1. **Hook.** Write FIVE against [the 21 formulas](hooks.json), run them through `hookscore.py`,
   keep the top two, and show the user both with their scores. Never hand over one hook.
2. **The turn** (0:15-0:45). Say what the video is going to do, in one sentence, and start doing it.
   No channel intro, no "before we get started", no subscribe pitch. Those are the single most
   common cause of the 0:30 cliff.
3. **The body.** One idea per beat. Mark each beat with what is ON SCREEN, not just what is said -
   a talking head with nothing to look at is a podcast.
4. **The payoff.** Deliver the thing the hook promised, explicitly, and say that you are delivering
   it: "that is the prompt, it is in the description".
5. **The close.** One ask. Not three.

## What to hand back

- the two best hooks with their scored panels
- the script, beat by beat, with `[ON SCREEN: ...]` on every beat
- the runtime estimate at 150 words per minute
- one line naming which formula the winning hook used and why it fits this idea

## Language

`hookscore.py` scores English, Vietnamese (with diacritics) and mixed hooks. The Vietnamese length band is
13-34 syllables, the same ten seconds of speech as 9-24 English words, and `hooks.json` carries a
Vietnamese pattern list and an `example_vi` for each formula. The scoring was validated on English
hooks only; treat Vietnamese scores as a second opinion, not a measurement.

## The gate

Nothing here publishes. This skill writes; publishing goes through `yt-policy` then `yt-upload`, never from here. Every output ends in a block the user
copies, and the last line of every run is the question: **ship it, or change it?**
