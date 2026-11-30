---
name: yt-audience
description: >-
  Khoanh tệp khán giả, đặt tên kênh, và chọn từ ngữ tiêu đề giống các video đối thủ để được đề xuất
  cạnh họ. Dùng khi "đặt tên kênh", "khán giả của tôi là ai", "tại sao video không được đề xuất", hoặc
  khi Suggested traffic < 50%. Viết tiêu đề + thumbnail cho một video: yt-package. / Audience, channel
  name, title similarity.
---

# yt-audience — Khoanh Tệp & Độ Giống Tiêu Đề

Skill này dựa trên nghiên cứu 2.911 video đối chứng, 1.667 tiêu đề đo cosine similarity, và phân cụm thủ công 3 phân khúc khán giả tâm lý.

## 1. Khoanh tệp khán giả (1 Phân khúc = 1 Kênh)

### Tại sao phải chọn 1 phân khúc duy nhất
Trộn nhiều "giọng nói" (voice) phá tín hiệu thuật toán. Mỗi phân khúc cần lời hứa cảm xúc khác nhau trong tiêu đề.

### 3 phân khúc mẫu (Tâm lý — áp dụng được cho nhiều ngách)

| Phân khúc | Insight cốt lõi | Lời hứa trong tiêu đề | Giọng điệu |
| :--- | :--- | :--- | :--- |
| **"Tôi có bị lỗi không?"** | Lệch so với số đông | Giải oan / Xác nhận | Dịu dàng, không phán xét |
| **"Tôi giỏi hơn họ nghĩ"** | Bị đánh giá thấp | Đo lại / Đưa dữ liệu | Tự tin, có số liệu |
| **"Thói quen này nói gì về tôi?"** | Tò mò về bản thân | Giải mã / Tặng quà | Khám phá, bất ngờ |

- **Phân cụm tự động thất bại:** Hashtag trùng 88%, keyword kênh trùng 71%, format trùng 50%.
- **Phân cụm thủ công theo lời hứa tiêu đề:** Trùng chỉ 34%, tách rõ 3 nhóm không giao nhau (0% overlap).

### Kiểm tra tự nhận diện (Self-ID Test)
Khán giả phải **thoải mái tự gắn nhãn** với tên kênh/phân khúc. VD: "Người nghiêm túc" → OK. "Người thông minh" → Thất bại (không ai tự nhận mình thông minh).

## 2. Đặt tên kênh & Channel Keywords

### Quy tắc "Từ sống" vs "Từ chết"
- **Từ sống:** Có trong YouTube Search Auto-suggest (gõ 2–3 từ, xem gợi ý tự động).
- **Từ chết:** Từ văn chương, thơ mộng, hoặc bị chiếm bởi chủ đề khác → Không ai tìm → Thuật toán không hiểu.

### Thứ tự Channel Keywords
- **Tên kênh ĐẶT ĐẦU TIÊN** trong Channel Keywords (6/9 kênh thắng làm vậy).
- **Tên kênh ĐẶT CUỐI CÙNG** trong Tags của từng video.

### Kiểm tra trùng lặp
Tìm trong tab Channels: nhiều kênh cùng kiểu tên = tín hiệu tốt (thị trường có demand).

## 3. Độ giống tiêu đề (Title Similarity)

### Phát hiện quan trọng nhất
Chỉ 2 yếu tố có ý nghĩa thống kê để xuất hiện trong cột Đề xuất (Suggested):
1. **Lượt xem video** (`21×`, `p < 0.00001` — kết quả, không kiểm soát được).
2. **Độ giống tiêu đề với video mục tiêu** (`3.5×`, `p < 0.00001` — **100% kiểm soát được**).
- Độ dài video **không có tác dụng** (`0.97×`).

### Thang độ giống (Tiêu đề 10–11 từ, 1.667 video)

| Cosine Similarity | Từ chung | Tỷ lệ xuất hiện Suggested |
| :--- | :--- | :--- |
| <0.20 | <4 từ | 1.1–3.4% |
| 0.20–0.35 | 4–6 từ | 7.3–9.1% |
| 0.35–0.50 | 6–7 từ | 12.2% |
| >0.50 | >7 từ | 18.2% |

**Ngưỡng hành động tối thiểu: ≥0.20** (≥4 từ chung với video mục tiêu).

### Khung tiêu đề cố định (Title Frame)
Giữ **≥50% từ giống nhau** giữa các video của chính kênh để chúng tự đề xuất lẫn nhau.

## 4. Thumbnail cho mobile (58–70% xem trên điện thoại)

- **Chữ trên thumbnail chiếm >40% diện tích ảnh** (người xem 55+ tuổi, màn hình nhỏ).
- **Test đọc được ở 120px** (thu nhỏ thumbnail xuống kích thước ngón tay cái, chữ còn đọc được không?).
- Thiết kế cho mobile trước, desktop sau.

## 5. Quy trình viết tiêu đề mới

1. Thu thập 10–20 tiêu đề **video thắng** trong ngách (≥10× median views của kênh gốc).
2. Trích xuất **khung từ chung** (title frame) — những từ lặp lại ≥3 lần.
3. Viết tiêu đề mới sao cho **≥4 từ trùng** với ≥1 video mục tiêu (cosine ≥0.20).
4. Giữ **≤55 ký tự** để không bị cắt trên mobile.
5. Chạy `../yt-package/title.py` để kiểm tra độ dài và cấu trúc.

## Đầu ra

- Phân khúc khán giả được chọn (insight + lời hứa + giọng điệu).
- Gợi ý tên kênh (đã kiểm tra Auto-suggest + Self-ID + trùng lặp).
- Channel Keywords (đúng thứ tự).
- 5–10 tiêu đề video mẫu (đã kiểm tra cosine similarity ≥0.20).

## Cổng

Skill này chỉ phân tích và gợi ý. Không tạo video, không đăng bài.
