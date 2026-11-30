---
name: yt-diagnose
description: >-
  Chẩn đoán vì sao MỘT video ít view theo phễu Impressions → Nguồn traffic → CTR → Retention, và A/B
  test. Dùng khi "tại sao video ít view", "đọc analytics giúp tôi", "video nào cần sửa". Lấy số tự
  động: yt-analytics. Video bị bỏ ở phút nào: yt-retention. Cả kênh: yt-audit. / Diagnose one video's
  funnel.
---

# yt-diagnose — Chẩn Đoán Phễu & Thử Nghiệm

Skill này dựa trên quy trình đọc chỉ số 6 bước (9.540 video, 87 kênh), phễu 3 cửa (Impressions → CTR → Retention), và phương pháp A/B cần ~35 video/nhánh (σ ≈ 7.4 pts).

## Nguyên tắc tối thượng

**KHÔNG BAO GIỜ đọc 1 con số đơn lẻ.** Luôn so sánh với:
1. Benchmark ngành.
2. Nguồn traffic (Suggested vs Browse vs Search).
3. Xu hướng theo thời gian (độ dốc, không phải ảnh chụp tĩnh).

## Thứ tự đọc bắt buộc (KHÔNG ĐẢO NGƯỢC)

```
Impressions → Nguồn traffic → CTR → Retention → Sub Conversion
```

## Bảng Benchmark

| Chỉ số | Đạt (Pass) | Cảnh báo (Alert) | Nguồn |
| :--- | :--- | :--- | :--- |
| Impressions/video | ≥20.000 | <5.000 | 87 kênh |
| CTR tổng | 4–6% | <3% | YouTube Creator Academy |
| CTR Suggested | >3.5% | <2.5% | 10 video nội bộ |
| Retention (AVD%) | ≥35–45% | <30% | 4 kênh nội bộ |
| Sub conversion | ≥1.2% | <0.8% | 2.911 video |
| Geo mục tiêu | ≥80% | <60% | 3 video đo |
| Suggested on-niche | ≥50% | <30% | 3 video đo |

## Quy trình chẩn đoán 6 bước

### Bước 1: Tìm Động cơ chính (Engine)
- Mở **Reach → Nguồn traffic** → Tìm nguồn có **watch time cao nhất** (không phải views cao nhất).
- Thường là **Suggested Videos** hoặc **Browse/Homepage**.

### Bước 2: Chấm 3 cửa CHỈ trên Engine
- **Cửa 1 (Impressions):** Bao nhiêu impressions từ Engine đó?
- **Cửa 2 (CTR):** CTR **riêng** trên Engine đó (không phải CTR tổng — CTR tổng thường bị thổi phồng bởi Channel Pages 100% và Search 40%).
- **Cửa 3 (Retention/AVD%):** AVD% **riêng** trên Engine đó.

### Bước 3: Tìm cửa hẹp nhất
- Cửa nào dưới benchmark thấp nhất = **điểm nghẽn chính**.
- VD: CTR Suggested 2.0% (dưới 2.5%) trong khi AVD% Suggested 38% (trên 35%) → Cửa 2 (CTR/Thumbnail) là điểm nghẽn.

### Bước 4: Đọc hình dạng biểu đồ theo thời gian
- **Dốc → Phẳng:** Qua test, đang chờ sóng tiếp.
- **Phẳng từ đầu:** Thất bại Cửa 1 (sai thị trường hoặc sai giờ đăng).
- **Dốc → Rơi đột ngột:** Qua test nhưng bị cắt sóng (Cửa 2 hoặc 3 thấp).

### Bước 5: Kiểm tra "Nội dung đề xuất video này" (Content suggesting this video)
- Mở **Reach → Suggested → Nội dung đề xuất** (nguồn).
- Nếu ≥50% video nguồn **lệch ngách** (VD: kênh tâm lý nhưng xuất hiện cạnh nhạc Ultraman, horror, thể dục 60+) → **Rò rỉ phân loại kênh** = nguyên nhân gốc không phải thumbnail xấu.

### Bước 6: Lọc nhiễu theo sample size
- **Tin tỷ lệ sớm, bỏ qua đếm sớm.**
- Sub/Like/Comment khi n < 100 views → vô nghĩa.
- CTR khi impressions < 500 → dao động lớn, chưa đáng tin.

## Hai bề mặt khác nhau

| Bề mặt | CTR | % Intentional Views | AVD | Vai trò |
| :--- | :--- | :--- | :--- | :--- |
| Browse/Homepage | Cao (5.3%) | 31% (tò mò) | Ngắn (4:52) | Khám phá lạnh |
| Suggested Videos | Thấp hơn (3.9%) | 96% (chủ đích) | Dài (5:29) | Giữ chân nóng |

**CTR Suggested là cửa gia hạn thực sự:** <2.5% bị cắt sóng, >3.5% được đẩy tiếp.

## Đọc độ dốc CTR (phát hiện quan trọng)

**Đọc CTR theo mẫu mở rộng (expanding sample), không phải ảnh chụp tĩnh:**
- V7: Impressions tăng **18×** (3.911 → 70.746) trong khi CTR **tăng +1.80 pts** (2.94% → 4.74%) → Thuật toán liên tục gia hạn.
- V9: CTR **giảm** (3.19% → 1.80%) khi mẫu tăng 1.7× → Bị cắt sóng.

## Chẩn đoán Retention (khi có đường cong, cần ~2 ngày)

### 4 hình dạng & nghĩa

| Hình dạng | Chẩn đoán |
| :--- | :--- |
| Rơi dốc vài giây đầu → phẳng | Lệch kỳ vọng (tiêu đề/thumbnail hứa khác nội dung) |
| Rơi đều không có vách | Thiếu nhịp/neo tương tác (monotone) |
| Vách đột ngột (sharp dip) | Đoạn chán/bỏ qua (boring segment) |
| Nhọn lên (spike) | Xem lại/cần giải thích (rewatch point) |

### Phương pháp Scrub-to-Cliff
1. **Tắt tiếng** 30 giây đầu video.
2. So sánh hình ảnh với tiêu đề: Khán giả có nhận ra đúng chủ đề ngay không?
3. Đánh dấu từng vách trên retention curve, đối chiếu với script/phụ đề theo giây.

## A/B Testing

### Sample size cần thiết (σ ≈ 7.4 pts retention, 95% CI, 80% power)
- Phát hiện **cải thiện 5 pts:** ~35 video/nhánh.
- Phát hiện **cải thiện 10 pts:** ~9 video/nhánh.

### Quy tắc thay đổi đơn biến
- Mỗi lần retest: **CHỈ thay 1 biến** (thumbnail HOẶC tiêu đề HOẶC hook HOẶC giờ đăng).
- Ghi nhật ký: Biến thay đổi, giá trị cũ/mới, kết quả impressions/CTR/retention trước/sau.

## Checklist 6 câu hỏi treo tường

1. ☐ Nguồn traffic #1 có phải algo-driven (Suggested/Browse) không?
2. ☐ CTR **riêng trên Suggested** có ≥3.5% không?
3. ☐ AVD% **riêng trên Engine** có ≥35% không?
4. ☐ ≥80% views từ đúng quốc gia mục tiêu?
5. ☐ ≥50% video trong "Nội dung đề xuất" đúng ngách?
6. ☐ Views/Unique Viewers ≤2 trong tuần đầu?

## Đầu ra

- Bảng chẩn đoán phễu 3 cửa (Xanh/Vàng/Đỏ cho từng cửa).
- Điểm nghẽn chính được xác định (chỉ 1 — cửa hẹp nhất).
- Kế hoạch sửa 1 biến cụ thể cho tuần tới.
- Nhật ký A/B test (nếu đang chạy).

## Cổng

Skill này đọc số liệu và chẩn đoán. Không sửa video, không đăng bài.
