---
name: yt-video
description: >-
  Cắt, ghép và hoàn thiện file video bằng ffmpeg theo timecode bạn đưa: giữ/bỏ đoạn, ghép intro/outro,
  chuẩn âm lượng -14 LUFS, nhạc nền, phụ đề, chụp frame. Dùng cho "cắt từ 0:30 đến 2:15", "ghép
  intro", "âm lượng nhỏ quá", "lấy một frame". Tìm chỗ thừa tự động: yt-edit. Dựng từ ảnh:
  yt-assemble. / ffmpeg trims, joins, loudness.
---
# yt-video

Các thao tác dựng video hằng ngày, mỗi thao tác là một lệnh. Khác `yt-edit`: `yt-edit` tìm chỗ cần
cắt từ transcript (khoảng lặng, "ừm", nói lại); skill này làm theo timecode người dùng đưa ra.

```bash
python3 video.py info raw.mp4 intro.mp4                          # luôn chạy trước tiên
python3 video.py trim raw.mp4 --keep "00:30-02:15,03:00-04:10"   # giữ các đoạn, nối lại
python3 video.py trim raw.mp4 --cut "00:00-00:12"                # bỏ các đoạn
python3 video.py concat intro.mp4 main.mp4 outro.mp4 -o final.mp4
python3 video.py loudnorm final.mp4                              # -14 LUFS
python3 video.py music final.mp4 --track bgm.mp3 --volume 0.12 --duck
python3 video.py subs final.mp4 --srt final.vi.srt               # track phụ đề mềm
python3 video.py frame final.mp4 --at 01:23 --size 1920x1080     # ảnh nền thumbnail
```

Cờ chung: `-o out.mp4`, `--dry-run` (chỉ in lệnh ffmpeg), `--fast` (encoder phần cứng của Mac,
nhanh gấp nhiều lần), `--force` (cho ghi đè). Mặc định không bao giờ ghi đè: file ra là
`<tên>.trim.mp4`, `<tên>.loud.mp4`... nằm cạnh file gốc.

## Quy trình

1. `info` mọi file đầu vào. Biết thời lượng, khung hình, có audio hay không trước khi cắt.
2. Thời lượng dài (hơn ~10 phút) hoặc nhiều bước: dùng `--fast` cho các bản nháp, bản cuối mới bỏ.
3. Nhiều bước thì nối theo thứ tự: `trim` → `concat` → `music` → `loudnorm` (luôn cuối cùng, vì
   nhạc làm đổi âm lượng) → `subs`. Mỗi bước đọc file ra của bước trước.
4. Báo cho người dùng đường dẫn file cuối và thời lượng. Không tự mở, không tự xoá file trung gian.

## Ghi chú từng lệnh

- **trim**: re-encode để cắt đúng frame. `--copy` không encode lại (vài giây cho file 1 giờ)
  nhưng chỉ cắt được ở keyframe, lệch tối đa vài giây, và chỉ cho một đoạn.
- **concat**: clip khác kích thước/fps vẫn ghép được; khung lấy theo clip lớn nhất (hoặc `--size`), fps cao nhất,
  clip lệch tỉ lệ được thêm viền đen, không bị kéo méo. Clip không có tiếng được lót im lặng.
- **loudnorm**: YouTube hạ âm video to hơn -14 LUFS và không nâng video nhỏ hơn. Video chỉ copy,
  không encode lại.
- **music**: nhạc tự lặp cho đủ dài, fade vào 1s, fade ra 2s. `--duck` hạ nhạc khi có người nói.
  Chỉ dùng nhạc người dùng có quyền (YouTube Audio Library, nhạc đã mua license); nhạc có bản quyền
  sẽ bị Content ID claim hoặc chặn.
- **subs**: mặc định gắn track phụ đề mềm vào file (bật/tắt được trong player). YouTube **bỏ qua**
  track này. Cho YouTube thì upload `.srt` làm caption (`yt-upload --captions`), vừa tốt cho tìm
  kiếm vừa sửa được sau. `--burn` vẽ chữ vào hình, cần ffmpeg có libass; bản ffmpeg Homebrew hiện
  tại trên máy này **không có**, lệnh sẽ báo lỗi kèm cách cài.
- **frame**: `--size 1280x720` cắt-lấp đúng khung thumbnail. Lấy 3-5 frame ở các thời điểm khác
  nhau để người dùng chọn; chữ trên thumbnail xem `yt-package`.

## Khi lỗi

- Lỗi ffmpeg: chạy lại với `--dry-run`, xem lệnh, sửa tham số. Không lặp lại y nguyên lệnh lỗi.
- Âm thanh lệch hình sau khi cắt video quay điện thoại (VFR): `trim` đã ép fps cố định; nếu vẫn
  lệch, `concat` một file duy nhất với `--fps 30` để chuẩn hoá.

## The gate

Skill này chỉ tạo file mới. Không xoá file gốc, không đăng gì. Đăng là việc của `yt-upload`, và
người dùng phải xem bản cuối trước. Câu cuối mỗi lần chạy: **xem thử rồi đăng, hay sửa tiếp?**
