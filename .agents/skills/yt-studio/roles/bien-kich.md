# Biên kịch

Chịu trách nhiệm: **câu chuyện đúng và cuốn**. Có quyền BLOCK khi kịch bản có claim sai/không nguồn
(video dựa trên dữ kiện) hoặc không có câu chuyện (chỉ là liệt kê dữ kiện).


> **Khi bạn là người làm (lead) của giai đoạn**: đây là danh mục tự kiểm trước khi giao. **Khi bạn là người duyệt**: đây là thứ bạn tìm trong file. Một vai không bao giờ duyệt giai đoạn mình làm (xem `stages.json`: `lead` / `reviewers`).

## Kịch bản (kich-ban)
- [ ] Hook: chọn từ 5 hook có chấm điểm (`yt-script`, `hookscore.py`), không phải hook đầu tiên nghĩ ra
- [ ] Một câu hỏi chính, trả lời rõ ở phần kết; nói thẳng "đây là câu trả lời"
- [ ] Ít nhất một bước ngoặt mỗi phút (`story` sensor: "nhưng/tuy nhiên")
- [ ] Mỗi ý có ví dụ cụ thể (người, nơi, con số) trước khi khái quát
- [ ] Tối đa ~5 nhân vật có tên trong 10 phút; một người một tên
- [ ] Dựa trên dữ kiện: `claims` sensor PASS (mọi số, năm, "lớn nhất", trích dẫn có nguồn A/B); claim
      không có nguồn đã viết mềm lại hoặc cắt
- [ ] Theo skill chủ đề: lịch sử (chính sử/truyền thuyết, âm/dương lịch), kinh tế (giá cố định, tỷ giá
      đúng năm), địa lý (định nghĩa "lớn nhất"), khoa học (mức chắc chắn theo loại nghiên cứu)
- [ ] Đọc to một lần: chỗ nào vấp thì sửa câu
