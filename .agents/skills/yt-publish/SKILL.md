---
name: yt-publish
description: >-
  Chọn GIỜ đăng bằng độ trễ sweep 12-13 giờ, vệ sinh số liệu 48 giờ đầu, vòng đời 4 pha của video.
  Dùng khi "đăng lúc mấy giờ", "video bị chết", "có nên xóa video", video đứng yên sau 24 giờ. Thao
  tác đăng lên YouTube: yt-upload. / When to publish, video lifecycle.
---

# yt-publish — Toán Giờ Đăng & Vệ Sinh Số Liệu

Skill này dựa trên phân tích 10 video nội bộ (113.425 impressions, 13.609 views), đo sweep delay trên 5 video liên tiếp, và kiểm chứng 4 pha vòng đời thuật toán.

## 1. Tính giờ đăng bằng toán (không đoán)

### Phát hiện cốt lõi
Đợt đẩy Homepage đầu tiên luôn đến vào **giờ thứ 12–13** sau khi đăng (đo trên 5 video liên tiếp).

### Công thức
```
Giờ đăng + Độ trễ sweep (12–13h) = Khung giờ xem cao điểm
```

### Ví dụ (thị trường Nhật Bản, `n = 5`)
- Đăng **18:45** → Sweep đến lúc **06:45** (vùng chết 02:00–06:00) → **Thất bại**.
- Đăng **23:00–24:00** → Sweep đến lúc **11:00–13:00** (giờ nghỉ trưa, 22% imp) → **3/3 thành công**.

### Khung giờ xem theo dữ liệu (tổng impressions theo giờ)
- **Trưa 12:00–14:00:** 22% impressions (đỉnh lúc 14h).
- **Tối 20:00–23:00:** 25% impressions (đỉnh lúc 21–22h).
- **Vùng chết 02:00–06:00:** Chỉ ~2–3%/giờ.

### Áp dụng cho thị trường Việt Nam
1. Xác định **khung giờ xem cao điểm** của tệp khán giả (Analytics → Audience → Thời điểm khán giả hoạt động).
2. **Trừ ngược 12–13 giờ** = giờ đăng lý tưởng.
3. Nếu chưa có dữ liệu: thử đăng **lệch giờ nhau** (VD: 11:00, 19:00, 23:00) trên 3 video liên tiếp, đo số impressions @13h sau mỗi video.

## 2. Vệ sinh số liệu (Data Hygiene)

### Quy tắc tỷ lệ Views/Unique Viewers
- **Views ÷ Unique Viewers > 2** trong tuần đầu = dữ liệu bẩn.
- VD: 154 views từ 13 viewers = 11.8× → CTR 7.1% là giả.

### 5 hành vi tránh tuyệt đối trong 48 giờ đầu

1. **KHÔNG tự xem video** của mình.
2. **KHÔNG chia sẻ link** cho bạn bè/gia đình (họ không phải tệp khán giả → phá tín hiệu Cửa 1).
3. **KHÔNG xem analytics liên tục** (1 lần/ngày là đủ).
4. **KHÔNG gửi link vào nhóm chat** sai thị trường.
5. Chỉ kiểm tra số liệu trong **YouTube Studio Analytics** (không phải trang xem công khai).

## 3. Vòng đời thuật toán 4 pha

### Pha 1 — Test (Ngày 1)
- YouTube gieo impressions đầu tiên (892–4.061 imp, tuỳ kênh).
- **Hành động:** Không làm gì. Để thuật toán test.

### Pha 2 — Đo (Ngày 2)
- Impressions **luôn rơi mạnh** (4/4 video đo được đều rơi, VD: 4.061 → 468).
- **⚠️ KHÔNG BAO GIỜ giết video vào Ngày 2.**
- Đây là thuật toán đang xử lý dữ liệu, không phải video thất bại.

### Pha 3 — Đặt cược (Ngày 3–5)
- Video thắng được **2–4× sóng gieo** (VD: V3 đạt 9.774 imp/ngày).
- **Mọi packaging/hook phải sẵn sàng TRƯỚC khi đăng** — không kịp sửa trong pha này.

### Pha 4 — Cắt sóng (Cut-off)
- Rơi đột ngột 1 bước (9.774 → +2–3 imp/giờ), **không phải rơi dần**.
- Đây là điểm cuối tự nhiên của đợt phân phối.

## 4. Đăng lại (Retest) video chết

### Khi nào có thể retest
- Video đã qua hết Pha 4 (sóng imp phẳng hoàn toàn ≥48h).
- **Chỉ thay đổi DUY NHẤT 1 biến** mỗi lần retest (VD: chỉ thumbnail, HOẶC chỉ tiêu đề).

### Kết quả đo được
- Chỉnh metadata V1 mở lại impressions **×3.9** (954 → 3.720).
- Nhưng chỉ hoạt động nếu thay đổi đó **thực sự cải thiện tương tác người xem**.

## 5. Hiệu ứng Hào quang (Halo Effect)

Khi 1 video bùng nổ (VD: V7 đạt 10.615 views, 70.746 imp):
- Tất cả 6 video cũ được đẩy lại impressions trong ~1 ngày (V4 +829, V3 +384, V2 +295...).
- Tổng kênh nhảy: 93.499 → 113.425 impressions.

## 6. Quy tắc 30 giờ

**Chờ tối thiểu 30 giờ phẳng** trước khi kết luận video chết. YouTube test theo batch — Video 2 từng phẳng suốt 16 giờ trước khi nhận 1.041 impressions.

## Đầu ra

- Giờ đăng được tính theo công thức (không phải đoán).
- Checklist vệ sinh số liệu 48h đầu.
- Chẩn đoán pha hiện tại của video (Pha 1/2/3/4).
- Khuyến nghị: **Chờ** / **Retest (thay 1 biến)** / **Đổi thị trường**.

## Cổng

Skill này phân tích và khuyến nghị thời điểm. Không tự đăng video.
