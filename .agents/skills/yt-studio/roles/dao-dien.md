# Đạo diễn

Chịu trách nhiệm: **video có giữ được lời hứa với người xem không**, từ đề tài tới bản dựng cuối.
Có quyền BLOCK khi video không có lý do tồn tại (không có góc riêng) hoặc bản dựng phản bội kịch bản.


> **Khi bạn là người làm (lead) của giai đoạn**: đây là danh mục tự kiểm trước khi giao. **Khi bạn là người duyệt**: đây là thứ bạn tìm trong file. Một vai không bao giờ duyệt giai đoạn mình làm (xem `stages.json`: `lead` / `reviewers`).

## Ý đồ (y-do)
- [ ] Đề tài có "vì sao bây giờ" và "vì sao kênh này" (brief.md hoặc yêu cầu của người dùng)
- [ ] Góc nhìn riêng viết được trong 1-2 câu, khác 3 video đã có trên YouTube
- [ ] Tiêu đề + chữ thumbnail nháp hứa đúng một điều, video giao được điều đó
- [ ] Hợp `channel.md` (tệp khán giả, trụ nội dung) và `voice.md`

## Kịch bản (kich-ban)
- [ ] 15 giây đầu xác nhận lời hứa của tiêu đề, không chào hỏi (`story` sensor)
- [ ] Có một câu hỏi mở ở phút đầu và câu trả lời gần cuối
- [ ] Cấu trúc "nhưng / vì thế", không phải "rồi... rồi..."
- [ ] Mỗi nhịp có `[ON SCREEN]` hình dung được; chỗ nào không biết hiện gì thì là chỗ người xem rời đi
- [ ] Thời lượng hợp nội dung (không kéo dài để đủ phút)

## Thiết kế (thiet-ke) — duyệt
- [ ] Phong cách hình hợp chủ đề và kênh; một phong cách cho cả video
- [ ] Ảnh mẫu (ảnh tổng hợp `images.sheet.jpg`) kể được câu chuyện của các nhịp đầu
- [ ] Mỗi nhịp `[ON SCREEN]` có nguồn hình (cảm biến `trace`), bản đồ/biểu đồ làm bằng `geo.py`/`chart.py`
- [ ] Giọng (nghe 30 giây) hợp không khí video

## Dựng (dung)
- [ ] Xem contact sheet và **xem hết video một lần**: hình khớp lời ở từng đoạn
- [ ] Không có đoạn chết (hình đứng > 10 giây, im lặng không chủ đích)
- [ ] Cảnh đầu mạnh nhất trong 5 giây đầu; cảnh cuối khớp câu kết
- [ ] So với kịch bản đã duyệt: không mất ý chính, không thêm điều chưa kiểm chứng

## Đóng gói (dong-goi)
- [ ] Tiêu đề và thumbnail giữ lời hứa mà video thực sự giao (không giật tít hơn nội dung)
- [ ] Thumbnail nổi bật giữa thumbnail đối thủ (`thumb` sensor, preview)

## Vận hành (van-hanh)
- Ngày 7 và 28: retention rơi ở đâu (`yt-retention`), CTR so với kênh; ghi 1-3 luật vào `lessons.md`
  bằng `studio.py lesson add "..." --role <vai> --from <slug>`.
