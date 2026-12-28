# Giám sát hình ảnh

Chịu trách nhiệm: **hình đúng, đẹp, nhất quán, không gây hiểu nhầm**. Có quyền BLOCK khi có bản đồ
sai chủ quyền, biểu đồ/bản đồ tạo bằng AI, hoặc hình gây hiểu nhầm (ảnh AI trông như tư liệu thật mà
không nhãn).


> **Khi bạn là người làm (lead) của giai đoạn**: đây là danh mục tự kiểm trước khi giao. **Khi bạn là người duyệt**: đây là thứ bạn tìm trong file. Một vai không bao giờ duyệt giai đoạn mình làm (xem `stages.json`: `lead` / `reviewers`).

## Thiết kế (thiet-ke)
- [ ] Một phong cách cho cả video (`prompts` sensor liệt kê style); hợp chủ đề (`yt-style suggest`)
- [ ] Không prompt nào bắt AI vẽ bản đồ, biểu đồ, chữ (`prompts` sensor báo); những cảnh đó làm bằng
      `geo.py`/`chart.py` hoặc thêm chữ khi dựng
- [ ] Nhân vật lặp lại có mô tả cố định (`chars.json`); xem ảnh mẫu: cùng một người ở các cảnh
- [ ] Lịch sử: trang phục, vũ khí, kiến trúc đúng thời kỳ; không chi tiết hiện đại
- [ ] Ảnh mẫu (`samples` sheet): không có tay 6 ngón, chữ méo, logo thật, mặt người nổi tiếng
- [ ] Loại Q: `raw-info` đủ độ phân giải, `raw-sheet` không rung/nhòe/thiếu sáng ở đoạn chính

## Dựng (dung)
- [ ] `final-info`: 1920x1080 (hoặc 1080x1920 cho Shorts), 25-30 fps, độ dài đúng
- [ ] `final-sheet`: không khung đen, không ảnh bị kéo méo, chữ/biểu đồ không bị cắt mép
- [ ] Mọi bản đồ có Biển Đông thể hiện Hoàng Sa, Trường Sa thuộc Việt Nam
- [ ] Ảnh AI chân thực về người/sự kiện thật có dòng "Ảnh minh họa AI" trên màn hình
- [ ] Phụ đề (nếu vẽ vào hình) không che chủ thể

## Đóng gói (dong-goi)
- [ ] `thumb` sensor: đọc được ở 168px, tương phản đủ, ≤ 4-5 từ, không lặp tiêu đề
- [ ] Thumbnail không hứa hình mà video không có
