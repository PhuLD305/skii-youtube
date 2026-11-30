---
name: yt-localize
description: >-
  Đưa video ra ngôn ngữ khác: dịch phụ đề giữ nguyên timecode, dịch tiêu đề và mô tả giữ chương,
  link, hashtag, kiểm tra tốc độ đọc và độ dài dòng, gắn vào meta.json để yt-upload gửi cùng video,
  kiểm tra track lồng tiếng. Dùng cho "dịch video sang tiếng Anh", "phụ đề tiếng Anh", "đa ngôn ngữ",
  "tiêu đề tiếng Anh", "lồng tiếng", "đưa kênh ra quốc tế".
---
# yt-localize

```bash
python3 localize.py export work/x/joined.vi.srt                       # -> joined.vi.lines.json
#   agent dịch -> joined.en.lines.json  (giữ mọi "i", một dòng vào một dòng ra)
python3 localize.py build work/x/joined.vi.srt work/x/joined.en.lines.json   # -> joined.en.srt
python3 localize.py check-srt work/x/joined.en.srt
python3 localize.py meta work/x/meta.json --langs en,ja               # -> loc.json để dịch
#   agent dịch tiêu đề/mô tả trong loc.json
python3 localize.py check-meta work/x/meta.json work/x/loc.json
python3 localize.py merge work/x/meta.json work/x/loc.json            # localizations + extra_captions vào meta.json
python3 ../yt-upload/upload.py localize VIDEO_ID work/x/loc.json --yes   # cho video đã đăng
python3 localize.py audio work/x/final.mp4 work/x/dub.en.wav          # kiểm tra track lồng tiếng
```

## Làm gì trước

| Cách | Công sức | Hiệu quả |
|---|---|---|
| Tiêu đề + mô tả dịch | thấp | YouTube hiện tiêu đề theo ngôn ngữ người xem: có cơ hội xuất hiện ở tìm kiếm/đề xuất nước khác |
| Phụ đề dịch | trung bình | người xem nước ngoài xem được; YouTube có thêm chữ để hiểu video |
| Lồng tiếng (track âm thanh) | cao | người xem không cần đọc; chỉ thêm được trong Studio |

Bắt đầu với tiếng Anh. Thêm ngôn ngữ khác khi `yt-analytics video VIDEO_ID` cho thấy có người xem
từ nước đó.

## Dịch phụ đề

- Dịch từ **transcript cuối** (`joined.vi.srt` của `yt-pipeline`), đã sửa lỗi nhận dạng, không từ
  bản phụ đề tự động.
- Một cue vào, một cue ra. Không gộp, không tách, giữ mọi `"i"`. `build` từ chối nếu thiếu hoặc thừa.
- Viết cho người đọc kịp: `check-srt` báo cue vượt 21 ký tự/giây (Anh, Việt; tiếng Nhật/Trung 13),
  dòng quá 42 ký tự (Nhật/Trung 16), quá 2 dòng. Cue quá nhanh thì viết gọn lại, giữ ý.
- Tên riêng: giữ tên Việt có dấu lần đầu, kèm giải thích nếu cần ("Ngô Quyền, the Vietnamese
  general"). Thuật ngữ lịch sử, kinh tế: dùng cách gọi chuẩn trong tiếng đích ("Battle of Bạch Đằng").
- Số, đơn vị, ngày: đổi theo quy ước tiếng đích (1.000 → 1,000 trong tiếng Anh).
- Chủ quyền: bản dịch tiếng Anh vẫn viết "East Sea", "Paracel Islands (Hoàng Sa)", "Spratly
  Islands (Trường Sa)" như văn bản chính thức của Việt Nam; `yt-policy` gắn cờ "South China Sea".

## Dịch tiêu đề và mô tả

- Tiêu đề dịch là **viết lại cho người xem nước đó**, không dịch từng chữ: chạy qua `yt-package` với
  góc nhìn người nước ngoài (họ chưa biết Bạch Đằng là gì). Tối đa 100 ký tự.
- Mô tả: giữ **đúng các mốc chương** (`check-meta` so từng mốc), mọi link, số hashtag.
- `merge` chỉ ghi các ngôn ngữ đã qua kiểm tra; `meta.json` phải có `language` (ngôn ngữ gốc của video).

## Lồng tiếng

- Track âm thanh nhiều ngôn ngữ chỉ thêm được trong YouTube Studio (video > Ngôn ngữ > Thêm âm thanh),
  API không hỗ trợ; tính năng chưa mở cho mọi kênh. Một số kênh trong YPP có tự động lồng tiếng
  bằng AI của YouTube: bật/tắt trong Studio.
- Bản lồng tiếng phải dài bằng video (lệch ≤ 0,5 giây): `localize.py audio` kiểm tra.
- Giọng AI lồng tiếng: khai báo nội dung AI khi giọng nói nghe như người thật đang nói (`yt-policy`).

## The gate

Chỉ tạo file và sửa `meta.json`. Gửi lên YouTube là việc của `yt-upload` (cần `--yes`). Kết thúc bằng
danh sách ngôn ngữ đã sẵn sàng và câu hỏi: **gửi lên cùng video, hay sửa bản dịch nào?**
