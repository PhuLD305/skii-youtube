---
name: yt-transcribe
description: >-
  Tạo transcript .srt có timecode từ file video/audio TRÊN MÁY bằng Whisper (chưa cần đăng, không cần
  key). Dùng cho "tạo phụ đề cho file này", "gỡ băng", "transcribe", hoặc khi
  yt-edit/yt-assemble/yt-chapters cần .srt mà mới có file. Video đã có trên YouTube: yt-fetch. / Local
  Whisper transcription.
---
# yt-transcribe

`yt-edit`, `yt-shorts`, `yt-chapters` và `yt-retention` đều bắt đầu từ một `.srt`. `yt-fetch` chỉ
lấy được phụ đề của video đã lên YouTube; skill này làm từ file thô trên máy.

```bash
python3 transcribe.py raw.mp4                               # -> raw.vi.srt cạnh video
python3 transcribe.py raw.mp4 --prompt "Kiro, Golang, goroutine"
python3 transcribe.py raw.mp4 --json                        # thêm raw.vi.json
python3 transcribe.py raw.mp4 --lang en --model small       # tiếng Anh, model nhẹ
```

Không cần cài gì trước: thiếu backend thì script tự chạy qua `uv run --with mlx-whisper`, cài vào
cache của uv, không đụng Python hệ thống. Lần đầu tải model `turbo` (~1,6 GB, một lần).

## Chọn tham số

- `--lang`: mặc định `vi`. Luôn đặt đúng ngôn ngữ nói; `auto` hay đoán nhầm ở 30 giây đầu.
- `--model`: `turbo` (mặc định) là lựa chọn đúng cho tiếng Việt. `small` nhanh hơn nhiều nhưng sai
  dấu, sai từ chuyên môn rõ rệt; chỉ dùng cho bản nháp để tìm chỗ cắt.
- `--prompt`: tên người, tên kênh, thuật ngữ, từ tiếng Anh trong video tiếng Việt. Lấy từ
  `channel.md` và tiêu đề dự kiến. Đây là cách rẻ nhất để giảm lỗi chính tả.
- `--gap 0.5`: khoảng dừng tách cue. Khoảng lặng nằm GIỮA các cue, nên `yt-edit/deadair.py` thấy được.

Đo trên máy này (M1, 16 GB): `turbo` chạy 1,3x-4,7x thời gian thực, chậm hơn khi máy đang bận
RAM; video 20 phút mất khoảng 5-15 phút. `--no-words` nhanh hơn nhưng cue dài tới 15-30 giây, không
dùng được cho `yt-edit`. Video dài: chạy nền, ghi log ra file, đừng chờ trong lệnh có timeout ngắn.

## Đọc kết quả

Script in một dòng tóm tắt và danh sách cảnh báo. **Không `cat` cả file .srt vào context** với
video dài; chỉ đọc đoạn cần dùng (`sed -n`, `grep`). File này là đầu vào cho tool khác, không phải
để đọc hết.

- `removed ... (Whisper hallucination)`: câu Whisper bịa ra trên đoạn im lặng/nhạc ("Hãy subscribe
  cho kênh Ghiền Mì Gõ", "Subtitles by Amara.org"). Đã xoá.
- `check ... (N identical lines ...)`: 3 câu giống hệt liền nhau. Có thể Whisper bị lặp, cũng có
  thể người nói lặp thật, nên **không xoá tự động**. Nghe lại đoạn đó.
- `check ...`: câu hay bị bịa nhưng có thể có thật ("đăng ký kênh"). Nhìn timecode, nghe lại nếu cần.

Whisper vẫn nghe nhầm tên riêng, số, từ tiếng Anh. Trước khi đưa .srt lên YouTube làm caption,
người dùng nên đọc lướt một lượt hoặc sửa trong Studio.

## Thứ tự trong luồng dựng

Timecode chỉ đúng với **đúng file đã transcribe**. Cắt xong thì transcript cũ sai giờ:
- Transcribe `raw.mp4` để tìm chỗ cắt (`yt-edit`, `yt-shorts`). `--model small` là đủ.
- Transcribe lại file đã dựng xong (trước khi chèn nhạc, vì nhạc làm Whisper nghe kém) để làm
  caption và chapters. Dùng `turbo`.

## The gate

Chỉ tạo file .srt/.json. Không gửi audio đi đâu; mọi thứ chạy trên máy.
