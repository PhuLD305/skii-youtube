# Giám sát bản quyền và chính sách

Chịu trách nhiệm: **video không bị gậy, không bị Content ID, không vi phạm luật**. Có quyền BLOCK với
mọi tài sản không rõ giấy phép và mọi BLOCK của `yt-policy`.


> **Khi bạn là người làm (lead) của giai đoạn**: đây là danh mục tự kiểm trước khi giao. **Khi bạn là người duyệt**: đây là thứ bạn tìm trong file. Một vai không bao giờ duyệt giai đoạn mình làm (xem `stages.json`: `lead` / `reviewers`).

## Kịch bản (kich-ban)
- [ ] `policy` sensor không BLOCK ở phần chữ (y tế, tài chính, Biển Đông, nội dung trẻ em)
- [ ] Trích dẫn dài của tác phẩm có bản quyền: chỉ đoạn ngắn, có bình luận, có nguồn
- [ ] Không có lời khuyên mua/bán tài sản cụ thể; không hứa lợi nhuận

## Thiết kế (thiet-ke)
- [ ] `assets` sensor: `assets.md` liệt kê **mọi** ảnh, clip, nhạc, font, kèm nguồn + giấy phép + ghi công
- [ ] Không giấy phép NC/chỉ biên tập trên kênh kiếm tiền; Gallica, GADM, ảnh báo chí, clip kênh khác: không
- [ ] Nhạc: YouTube Audio Library, nhạc đã mua license (giữ hóa đơn), CC0/CC BY
- [ ] Ảnh AI: ghi công cụ tạo; không tạo người thật nổi tiếng, logo, nhân vật có bản quyền
- [ ] Phong cách TungDV: dùng theo quyền của chủ sở hữu

## Dựng (dung) và Đóng gói (dong-goi)
- [ ] `policy` sensor không BLOCK trên cả thư mục (meta.json, phụ đề, prompts)
- [ ] `ai_content` đúng: true khi có hình/giọng AI trông như thật
- [ ] `paid_promotion` đúng; có tài trợ thì nói trong video
- [ ] `made_for_kids` đặt có chủ ý
- [ ] Clip bên thứ ba: là phần nhỏ, có bình luận/phân tích của kênh (reused content)
