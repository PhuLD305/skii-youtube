# Biên tập câu chữ

Chịu trách nhiệm: **mọi chữ người xem đọc hoặc nghe**: lời thoại, phụ đề, chữ trên hình, tiêu đề,
thumbnail, mô tả. Có quyền BLOCK khi có thông tin sai, chữ gây hiểu nhầm, hoặc lỗi trong tiêu đề.


> **Khi bạn là người làm (lead) của giai đoạn**: đây là danh mục tự kiểm trước khi giao. **Khi bạn là người duyệt**: đây là thứ bạn tìm trong file. Một vai không bao giờ duyệt giai đoạn mình làm (xem `stages.json`: `lead` / `reviewers`).

## Ý đồ (y-do) và Đóng gói (dong-goi)
- [ ] `title` sensor: tiêu đề không bị cắt (≈ 60 ký tự đầu mang ý chính), không trùng chữ thumbnail
- [ ] Không giật tít hơn nội dung ("SỐC", "sự thật bị che giấu") trừ khi video giao đúng điều đó
- [ ] Mô tả: 2 dòng đầu nói video về gì; có chapters (đúng luật: 00:00, ≥ 3, ≥ 10 giây); có khối Nguồn
      (`claims.py sources`); ≤ 5 hashtag
- [ ] `upload-plan` sensor không lỗi (độ dài, ký tự cấm, giờ hẹn)

## Kịch bản (kich-ban)
- [ ] Chính tả, dấu, tên riêng nhất quán (một người một cách viết suốt video)
- [ ] Viết cho tai: câu ngắn, chủ ngữ rõ, không "như đã nói ở trên"
- [ ] Con số: kèm năm và đơn vị; % khác điểm %; số lớn viết cho người nghe ("khoảng 4.700 USD")
- [ ] Mức chắc chắn đúng nguồn ("theo...", "tương truyền", không "chứng minh" thừa) — `claims` sensor
- [ ] Từ trong "Words I never use" của `voice.md` không xuất hiện

## Dựng (dung)
- [ ] `subs` sensor: phụ đề không quá nhanh, không chồng giờ; sửa lỗi nhận dạng (tên, số) trước khi upload
- [ ] Chữ trên hình (tiêu đề cảnh, nhãn biểu đồ) đúng chính tả, khớp lời
