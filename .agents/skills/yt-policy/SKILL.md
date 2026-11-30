---
name: yt-policy
description: >-
  Kiểm tra trước khi đăng: chính sách cộng đồng và quảng cáo của YouTube, khai báo nội dung AI, quảng
  cáo trả phí, nội dung cho trẻ em, bản quyền nhạc/hình (Content ID, gậy bản quyền), nội dung tái sử
  dụng, thông tin sai lệch y tế/tài chính, điều kiện kiếm tiền (YPP), và các quy định Việt Nam (bản đồ,
  Biển Đông, quảng cáo thực phẩm chức năng, tư vấn đầu tư). Dùng trước mỗi lần đăng, hoặc khi hỏi
  "video này có bị gậy không", "có bật kiếm tiền được không", "có cần khai báo AI không".
---
# yt-policy

```bash
python3 policy.py check work/<slug>              # đọc meta.json, kịch bản, .srt, assets.md, prompts, claims
python3 policy.py check work/<slug> --strict     # WARN cũng tính là không đạt
python3 policy.py words                          # danh sách từ tool quét
```

Chạy sau khi có `meta.json` và bản dựng cuối, **trước** `yt-upload`. `BLOCK` = không đăng cho tới
khi sửa; `WARN` = người dùng quyết định có ý thức; `INFO` = nhắc việc file không thể hiện được.
Tool quét chữ, không xem được hình và giọng: agent vẫn phải xem thumbnail và lướt bản dựng cuối.

## Những gì tool kiểm

| Nhóm | BLOCK khi | Sửa |
|---|---|---|
| Khai báo AI | thiếu `ai_content`; dùng phong cách ảnh chân thực (`yt-style`) mà `ai_content: false` | đặt `ai_content: true`; ghi "Ảnh minh họa AI" trên màn hình |
| Quảng cáo trả phí | có chữ tài trợ / mã giảm giá / affiliate mà `paid_promotion` không phải true | `paid_promotion: true` và nói trong video |
| Y tế | "chữa khỏi", "thay thế thuốc", "chữa ung thư", "vắc-xin gây"... | viết lại theo WHO / Bộ Y tế, hoặc cắt (`yt-science`) |
| Tài chính | "chắc chắn lãi", "cam kết lợi nhuận", "x2 tài khoản" | bỏ hứa hẹn lợi nhuận (`yt-economics`) |
| Bản quyền | nhạc không ghi giấy phép; giấy phép NC/chỉ biên tập trong `assets.md` | thay bằng YouTube Audio Library / nhạc đã mua license / CC0, CC BY |
| Việt Nam | "South China Sea", "Nam Hải", "đường chín đoạn"...; TPCN có tài trợ mà thiếu câu "không phải là thuốc" | dùng "Biển Đông", "Hoàng Sa", "Trường Sa"; thêm câu bắt buộc |
| Metadata | tiêu đề > 100 ký tự; > 60 hashtag (YouTube bỏ qua tất cả) | rút gọn |
| Hành vi nguy hiểm | hướng dẫn chế bom, vũ khí | cắt |

WARN: tiêu đề IN HOA hoặc giật tít ("SỐC", "sự thật bị che giấu") khi video không giao đúng điều đó;
chửi thề mạnh (nhất là 30 giây đầu); bạo lực, máu me trong tiêu đề hoặc lặp nhiều; gọi mua/bán mã cụ
thể; `made_for_kids` chưa đặt rõ; nội dung có vẻ cho trẻ em mà chưa khai báo; nhiều clip bên thứ ba;
claim chưa có nguồn trong sổ của `yt-research`.

## Các chính sách cần nhớ

- **Gậy nguyên tắc cộng đồng**: lần vi phạm đầu thường là cảnh cáo (hết sau 90 ngày nếu học khóa
  chính sách). Sau đó là gậy: gậy 1 khóa đăng 1 tuần, gậy 2 khóa 2 tuần, 3 gậy trong 90 ngày là
  xóa kênh. Gậy bản quyền tính riêng, cũng 3 gậy là mất kênh.
- **Content ID** khác gậy: chủ bản quyền nhận doanh thu, chặn hoặc theo dõi video. Nhạc nền có bản
  quyền là nguồn claim phổ biến nhất; xem kết quả kiểm tra bản quyền trong Studio trước khi để công khai.
- **Khai báo nội dung AI**: bắt buộc khi nội dung AI hoặc chỉnh sửa **trông như thật** (người thật
  nói/làm điều không có, cảnh sự kiện/địa điểm thật bị sửa, cảnh chân thực không có thật). Hoạt hình,
  tranh vẽ rõ ràng không thật, hiệu ứng, AI hỗ trợ sản xuất (viết kịch bản, phụ đề) thì không bắt buộc.
  `yt-upload` gửi khai báo qua `status.containsSyntheticMedia`.
- **Nội dung tái sử dụng / không nguyên bản (inauthentic)**: không được kiếm tiền khi phần chính là
  nội dung của người khác ít bình luận, hoặc video sản xuất hàng loạt theo khuôn (ảnh AI + giọng đọc
  máy, đăng dày, khác nhau rất ít). Giá trị riêng phải nằm ở nghiên cứu, lập luận, lời dẫn.
- **Nội dung cho trẻ em** là khai báo pháp lý (COPPA), không phải lựa chọn tiếp cận: video dành cho
  trẻ em mất bình luận, thông báo, quảng cáo cá nhân hóa. Khai sai có thể bị phạt.
- **Phù hợp với quảng cáo**: chửi thề mạnh, bạo lực/máu me, chủ đề nhạy cảm ở thumbnail, tiêu đề
  hoặc đầu video thường bị giới hạn quảng cáo. Khai báo tự đánh giá trong Studio trung thực.
- **Điều kiện YPP**: 1.000 sub + 4.000 giờ xem công khai/12 tháng, hoặc 10 triệu view Shorts/90 ngày.
  Từ 1/2/2027 kênh đăng ký mới cần 8.000 giờ hoặc 20 triệu view Shorts. Mức mở rộng (chỉ fan
  funding): 500 sub + 3 video công khai/90 ngày + 3.000 giờ hoặc 3 triệu view Shorts. Kênh không đăng
  gì 6 tháng có thể bị tắt kiếm tiền. Kiểm tra: `yt-analytics ypp`.

## Quy định Việt Nam đã có trong bộ skill

- Bản đồ phải thể hiện đúng chủ quyền, có Hoàng Sa, Trường Sa (`yt-geography`).
- Luật An ninh mạng 2018 cấm nội dung xuyên tạc lịch sử (`yt-history`).
- Quảng cáo thực phẩm bảo vệ sức khỏe phải có câu "Thực phẩm này không phải là thuốc, không có tác
  dụng thay thế thuốc chữa bệnh" (`yt-science`).
- Tư vấn đầu tư chứng khoán cần giấy phép (Luật Chứng khoán 2019) (`yt-economics`).

Đây là hướng dẫn thực hành, không phải tư vấn pháp lý. Nội dung có rủi ro pháp lý cao thì hỏi luật sư.

## The gate

Không sửa file, không đăng. Kết thúc bằng số BLOCK/WARN và câu hỏi: **sửa các BLOCK rồi kiểm lại,
hay xem từng WARN?** Còn BLOCK thì `yt-upload` không được chạy với `--yes`.
