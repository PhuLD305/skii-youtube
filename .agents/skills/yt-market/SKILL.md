---
name: yt-market
description: >-
  Chọn thị trường và tuyến nội dung (ngách) cho kênh MỚI bằng dữ liệu định lượng. Dùng khi "chọn
  ngách", "nên chọn ngách nào", "thị trường nào còn cơ hội", kênh dưới 10 video. Đề tài cho video tuần
  này, xu hướng đang hot: yt-trends. Lên lịch các video cụ thể: yt-plan. / Pick a niche for a new
  channel.
---

# yt-market — Chọn Vùng Biển & Đàn Cá

Skill này dựa trên nghiên cứu 77 ô thị trường, 17 kênh tâm lý Nhật Bản (629 video), và 87 kênh công khai (9.540 video). Mọi ngưỡng số liệu đều có nguồn thống kê.

## Nguyên tắc cốt lõi

- YouTube **kéo** video cho từng người xem (pull), không **đẩy** video ra đám đông (push).
- Kênh mới thắng bằng **1 video bùng nổ** (≥100k views), không bằng đều đặn 10 video tầm thường.
- **Đừng sáng tạo thứ đã thắng.** Mô phỏng các kênh mới đang thắng (không phải kênh lớn đã có subscriber base).

## Bước 1 — Chọn Vùng Biển (Chủ đề × Quốc gia)

### Quy trình kiểm tra nhanh 5 kênh

1. Tìm kiếm bằng ngôn ngữ bản địa của thị trường mục tiêu (≥8 truy vấn khác nhau).
2. Lọc "Năm nay" (This Year), sắp xếp theo Views.
3. Đếm: cần ≥8 video có ≥100k views.
4. Lấy **5 kênh** có video lớn nhất, kiểm tra tuổi kênh (ngày video đầu tiên).
5. Lấy **tuổi trung vị** của 5 kênh đó.

### Bảng chấm điểm thị trường

| Chỉ số | Xanh (Mở) | Vàng (Cẩn thận) | Đỏ (Đóng) |
| :--- | :--- | :--- | :--- |
| Tuổi trung vị kênh | ≤12 tháng | 12–24 tháng | >24 tháng |
| View trung vị top video | 150k–600k | 600k–1.5M | >1.5M |
| Tỷ lệ View/Sub trung vị | ≥10× | 5–10× | <5× |
| Có kênh ≤3 tháng đạt ≥100k? | Có | Không rõ | Không |

- **Độ chính xác:** Lấy 5 kênh = 91% chính xác | 3 kênh = 86% | Chỉ kiểm tra "có kênh trẻ không" = 67%.
- **Chỉ số dự đoán mạnh nhất:** Tuổi trung vị kênh (`rho = -0.756, p < 0.0001`).
- **Bẫy phản trực giác:** View trung vị cao (`>1.5M`) nghĩa là kênh cũ đã chiếm hết thị trường (`rho = -0.472`).

## Bước 2 — Chọn Đàn Cá (Tuyến nội dung có lực kéo)

### Sai lầm đắt nhất
So sánh view tuyệt đối giữa các kênh thay vì so sánh **trong cùng 1 kênh**.

### Quy trình 6 bước

1. Kéo toàn bộ video từ 15–20 kênh (≥600 video).
2. Tính **view trung vị riêng** của từng kênh.
3. Đánh dấu **video bùng nổ** = video đạt **≥10× view trung vị** của kênh đó.
4. Phân cụm theo chủ đề/topic.
5. **Chỉ giữ chủ đề bùng nổ trên ≥2 kênh khác nhau** (loại bỏ chủ đề chỉ nổ trên 1 kênh — có thể do yếu tố đặc thù).
6. Ưu tiên chủ đề ít nguồn cung (ít kênh đang làm) nhưng tỷ lệ bùng nổ cao.

## Bước 3 — Kiểm tra Cửa 1 sau 10 video

Nếu kênh đã có ≥10 video:
- **Impressions trung vị/video ≥20.000** → Đúng thị trường, tối ưu tiếp.
- **Impressions trung vị/video <5.000** → **Sai thị trường.** Đổi Chủ đề hoặc Quốc gia.
- **5.000–20.000** → Vùng xám, cần thêm dữ liệu.

## Những thứ KHÔNG phải tín hiệu xếp hạng (đã kiểm chứng)

- Trạng thái kiếm tiền (bật/tắt).
- Tần suất đăng video (`rho = +0.0103, p = 0.447, n = 9.101`).
- Tags (chỉ dùng sửa lỗi chính tả).
- Độ dài video hoặc định dạng.
- Số subscriber.
- "1 video tệ làm hỏng cả kênh" (sai — 81% kênh có video bùng nổ được nâng toàn kênh, `n = 47`).

## Đầu ra

- Bảng chấm điểm thị trường (Xanh/Vàng/Đỏ) cho từng ô Chủ đề × Quốc gia.
- Danh sách 3–5 tuyến nội dung có lực kéo (bùng nổ ≥2 kênh).
- Khuyến nghị: **Tiến vào** / **Thận trọng** / **Tránh**.

## Cổng

Skill này chỉ phân tích và khuyến nghị. Không tạo video, không đăng bài.
