---
name: yt-upload
description: >-
  Đăng video lên kênh của chính người dùng qua YouTube Data API: tiêu đề, mô tả, tag, riêng tư, hẹn
  giờ, thumbnail, phụ đề, playlist, khai báo AI, quảng cáo trả phí, tiêu đề đa ngôn ngữ; xem trạng
  thái. Dùng cho "đăng video lên YouTube", "upload", "hẹn giờ đăng", "đổi thumbnail". Chọn giờ đăng:
  yt-publish. Kiểm trước khi đăng: yt-policy. / Upload via the Data API.
---
# yt-upload

```bash
python3 upload.py auth                                   # một lần duy nhất
python3 upload.py upload final.mp4 --meta meta.json      # in kế hoạch, KHÔNG đăng
python3 upload.py upload final.mp4 --meta meta.json --yes
python3 upload.py thumbnail VIDEO_ID thumb.jpg --yes
python3 upload.py captions VIDEO_ID final.vi.srt --lang vi --yes
python3 upload.py localize VIDEO_ID loc.json --yes          # thêm tiêu đề/mô tả dịch cho video đã đăng
python3 upload.py status VIDEO_ID
```

## Quy trình (bắt buộc theo thứ tự)

0. Chạy `yt-policy` (`policy.py check work/<slug>`); còn BLOCK thì không đăng.
1. Đọc `channel.md` (ngôn ngữ, khung tiêu đề, giờ đăng đã chọn). Tiêu đề/mô tả/tag chưa có thì
   dùng `yt-package` / `yt-seo` để viết; không tự bịa rồi đăng.
2. Viết `meta.json` cạnh video:
   ```json
   {
     "title": "...",
     "description": "...",
     "tags": ["...", "..."],
     "privacy": "private",
     "publish_at": "2025-12-01T23:00:00+07:00",
     "category": "27",
     "language": "vi",
     "made_for_kids": false,
     "thumbnail": "thumb.jpg",
     "captions": "final.vi.srt",
     "playlist": "PLxxxx",
     "ai_content": false,
     "paid_promotion": false,
     "localizations": {"en": {"title": "...", "description": "..."}},
     "extra_captions": {"en": "final.en.srt"}
   }
   ```
   Bắt buộc: `title` và `ai_content` (true khi có hình/giọng AI hoặc chỉnh sửa trông như thật về
   người, sự kiện, địa điểm có thật; xem `yt-policy`). `paid_promotion` true khi có tài trợ.
   `localizations` và `extra_captions` do `yt-localize` viết. Giờ đăng: xem `yt-publish` (đăng + 12-13h = giờ cao điểm).
3. Chạy **không có `--yes`**. Script kiểm tra (tiêu đề ≤ 100 ký tự, mô tả ≤ 5000 byte, không có
   `<` `>`, giờ hẹn ở tương lai và có múi giờ) rồi in kế hoạch.
4. Đưa nguyên kế hoạch cho người dùng và hỏi. **Chỉ chạy `--yes` khi người dùng đồng ý rõ ràng
   trong lượt này.** "Làm đi" cho bước dựng video không tính là đồng ý đăng.
5. Sau khi đăng: ghi một dòng vào bảng "Video đã đăng" trong `channel.md` (ngày, tiêu đề), đưa
   link Studio cho người dùng, nhắc kiểm tra kết quả kiểm tra bản quyền trong Studio.

Mặc định là `private`. Không bao giờ tự chọn `public`; chỉ dùng khi người dùng nói rõ. Hẹn giờ thì
để `private` + `publish_at`, YouTube tự chuyển sang public đúng giờ.

## Setup (một lần, người dùng tự làm, khoảng 10 phút)

1. https://console.cloud.google.com → tạo project → bật **YouTube Data API v3**.
2. OAuth consent screen: External, thêm email của mình vào **Test users**.
3. Credentials → Create → OAuth client ID → **Desktop app** → tải JSON về, lưu tại
   `~/.config/yt-upload/client_secret.json`.
4. `pip install google-api-python-client google-auth-oauthlib`
5. `python3 upload.py auth` → đăng nhập bằng tài khoản sở hữu kênh.

Token lưu tại `~/.config/yt-upload/token.json` (quyền 600), không nằm trong repo. Không bao giờ
in, commit hay gửi nội dung hai file này.

## Giới hạn cần biết

- **Project chưa qua kiểm duyệt của Google**: mọi video upload qua API bị khoá ở chế độ
  private, kể cả khi đặt `public`. Mở thủ công trong Studio, hoặc xin audit API của YouTube.
- **Quota**: 10.000 đơn vị/ngày. Một lần upload tốn khoảng 100 (YouTube hạ từ ~1.600 trong năm
  2025), phụ đề 400, thumbnail 50. Hết quota thì đợi tới nửa đêm giờ Pacific; không thử lại liên tục.
- **App ở chế độ Testing**: token hết hạn sau 7 ngày, phải chạy lại `auth`.
- **Thumbnail tuỳ chỉnh**: kênh phải xác minh số điện thoại. Ảnh JPEG/PNG ≤ 50 MB, 16:9, YouTube khuyên 3840x2160
  (`yt-video frame --size 1280x720`).
- Thumbnail, phụ đề, playlist chạy sau upload; nếu lỗi thì video vẫn đã lên, chạy lại riêng lệnh
  `thumbnail` / `captions`, không upload lại video (tạo bản trùng).

## The gate

Đây là skill duy nhất trong bộ có thể đăng lên kênh. Không có `--yes` thì không có gì bị gửi đi.
Không xoá video, không sửa video đã có ngoài thumbnail/phụ đề. Câu cuối trước khi đăng:
**đăng với kế hoạch này, hay sửa?**
