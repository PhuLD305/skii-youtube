---
name: yt-assemble
description: >-
  Dựng video từ giọng đọc và các cảnh (ảnh AI, clip Veo, biểu đồ, bản đồ) theo timecode lời nói:
  zoom/lướt trên ảnh, nhạc nền tự nhỏ khi có lời, phụ đề, bản ngang và dọc. Dùng cho "ghép ảnh thành
  video", "dựng video từ giọng đọc", "video faceless". Cắt/ghép file quay có sẵn: yt-video. Tìm chỗ
  thừa trong file quay: yt-edit. / Build a narrated video from images and clips.
---
# yt-assemble

```bash
python3 assemble.py plan --srt work/x/voice.clean.vi.srt --scenes work/x/images -o work/x/timeline.json
python3 assemble.py check work/x/timeline.json --audio work/x/voice.clean.wav
python3 assemble.py render work/x/timeline.json --audio work/x/voice.clean.wav --fast -o work/x/draft.mp4
python3 assemble.py render work/x/timeline.json --audio work/x/voice.clean.wav \
    --music work/x/bgm.mp3 --subs work/x/voice.clean.vi.srt -o work/x/final.mp4
python3 assemble.py render ... --size 1080x1920 -o work/x/short.mp4        # Shorts
```

## Luồng

1. Giọng đọc: thu hoặc TTS → `yt-voice clean` → `voice.clean.wav`.
2. Timecode: `yt-transcribe voice.clean.wav --prompt "tên riêng"` → `voice.clean.vi.srt`.
3. Cảnh: `yt-style scenes` ra prompt có số `[01]`, `[02]`...; tạo hình, lưu tên `01.png`, `02.png`...
   vào `images/`. Biểu đồ (`chart.py`, cả MP4 động) và bản đồ (`geo.py`) đặt cùng thư mục, tên có
   chữ `chart`/`map` (ví dụ `07_chart.png`) để được giữ nguyên khung, không zoom.
4. `plan` chia lời đọc thành bấy nhiêu đoạn, cắt ở chỗ ngừng giữa các câu hoặc ở dấu câu, không bao
   giờ giữa một câu đang nói. Mở `timeline.json`, sửa ranh giới nếu một hình cần khớp đúng một chữ.
5. `check`, rồi `render --fast` bản nháp, xem lại, rồi `render` bản cuối.

## timeline.json

```json
{"n": 3, "file": "images/03.png", "start": 9.2, "end": 14.8, "motion": "zoom-out", "fit": "cover", "text": "..."}
```
- `motion`: zoom-in, zoom-out, pan-left, pan-right, pan-up, pan-down, none. `plan` luân phiên 4
  kiểu để không lặp; zoom 10% trong cả cảnh là đủ thấy mà không chóng mặt.
- `fit`: `cover` (cắt cho đầy khung) hoặc `contain` (giữ cả hình trên nền mờ của chính nó). Ảnh 16:9
  trong video 9:16 nên dùng `contain`, hoặc tạo ảnh dọc riêng.
- Clip video tự lặp nếu ngắn hơn đoạn, tự cắt nếu dài hơn; tiếng của clip bị bỏ (lời đọc là tiếng chính).

## Nhịp

- 4-6 giây một ảnh cho video giải thích; `check` cảnh báo cảnh dưới 1,5 giây (lóe qua) và ảnh tĩnh
  trên 10 giây (người xem rời mắt). Đoạn kể dài: dùng 2 ảnh hoặc một clip.
- Đổi cảnh ở đầu câu mới, không ở giữa câu.
- Cắt thẳng (mặc định) hợp với video giải thích. `--dip 0.3` (mờ qua đen) chỉ dùng cho chuyển chương.

## Âm thanh

- `--music`: nhạc tự lặp, fade vào/ra, tự nhỏ khi có lời (sidechain), cả bản trộn chuẩn -14 LUFS.
  Nhạc phải có giấy phép, ghi vào `assets.md` (`yt-policy` sẽ kiểm).
- Đầu ra dài đúng bằng giọng đọc; cảnh cuối tự kéo dài hoặc cắt cho khớp.

## Hiệu năng và lỗi

- Mỗi cảnh được dựng một lần vào `.assemble_cache/`; sửa một cảnh chỉ dựng lại cảnh đó.
- Video 10 phút khoảng 120 cảnh: bản cuối mất vài phút trên M1, `--fast` nhanh hơn nhiều.
- Phụ đề: `--subs` gắn track mềm. Vẽ chữ vào hình (`--burn`) cần ffmpeg có libass (máy hiện tại
  không có). Cho YouTube, upload `.srt` làm caption qua `yt-upload`.

## The gate

Chỉ tạo file trong `work/<slug>/`. Kết thúc bằng đường dẫn video, thời lượng, số cảnh, và câu hỏi:
**xem bản nháp rồi sửa cảnh nào, hay dựng bản cuối?**
