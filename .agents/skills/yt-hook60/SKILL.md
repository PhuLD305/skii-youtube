---
name: yt-hook60
description: >-
  Sửa 60 giây đầu của video dựa trên dữ liệu giữ chân và 5 cách sửa hình ảnh đã đo. Dùng khi "người
  xem bỏ đi ngay từ đầu", "sửa intro", "retention 30 giây đầu thấp". Viết hook cho kịch bản mới:
  yt-script. Đọc cả đường retention: yt-retention. / Fix the first 60 seconds.
---

# yt-hook60 — Hook 60 Giây & 5 Việc Sửa Ở Hình

Skill này dựa trên phân tích so sánh 21 video đối thủ (787k–3.37M views, 17 kênh) vs. 6 video tự sản xuất, kết hợp đường retention thực tế từ 4 kênh nội bộ và nghiên cứu học thuật (Loewenstein 1994, Mayer 2017, Lang 2000).

## Tại sao chỉ cần 60 giây đầu

- Video tốt nhất kênh: -25 pts trong 60s đầu, giữ 28% ở cuối.
- Video tệ nhất kênh: -52 pts trong 60s đầu, giữ 12% ở cuối.
- **Sau phút 1, cả hai đường retention rơi gần như song song.** Mọi thắng/thua xảy ra trong 60 giây đầu.
- Riêng **0–30 giây:** Mất **38.4 pts** (1.28 pts/giây — gấp 6× tốc độ rơi sau 30 giây).

## 4 Quy tắc vàng cho 60 giây đầu

### Quy tắc 1: Mở đầu bằng VẬT THỂ nhìn thấy, không phải cảm xúc trừu tượng
- ✅ "Cốc cà phê ấm, tiếng mưa ngoài cửa sổ"
- ❌ "Lồng ngực bình yên, tâm trí thả lỏng"
- Người lạ chưa tin bạn → cần neo thị giác (visual anchor) trước.

### Quy tắc 2: Câu mở đầu 10–20 ký tự (tiếng Việt)
- Trung bình video: ~29 ký tự/câu. Câu ≥35 ký tự mất thính giả.
- **Thêm nhiều câu ngắn** thay vì kéo dài 1 câu.

### Quy tắc 3: Đặt 1 câu hỏi trực tiếp cho người xem trước giây 60
- Câu hỏi ở giây 52 đã kéo retention từ rơi 74% → phẳng 72%.
- Tác dụng: neo tương tác (interactive anchor), người xem dừng lại suy nghĩ.

### Quy tắc 4: KHÔNG giảng lý thuyết/cơ chế trong phút 1
- Giải thích cơ chế não ở giây 54 → retention rơi xuống 49%.
- **Luôn đặt cảnh đời thường TRƯỚC giải thích khoa học.**

## 5 Bản sửa hình ảnh (đo từ 21 video đối thủ vs. 6 video mình)

### Sửa 1: Chữ lớn trên màn hình ngay giây 0 ⭐ (Độ chắc: Khá)
- Đối thủ: **21/21** (100%) có chữ trong 0–30 giây (14 phụ đề cứng, 4 bong bóng manga, 3 title card).
- Mình: **0/6** (5% khung hình có chữ).
- **Yêu cầu:** ≥5% chiều cao khung hình, ≤2 dòng, 3–4 giây, đọc được ở 25% kích thước.

### Sửa 2: Hiện đúng số/vật thể đang nói ⭐ (Độ chắc: Khá, Mayer `d = 1.30`)
- Đối thủ: **20/21** hiển thị đồng hồ 03:14, lịch, sổ hưu trí, biểu đồ tròn 120° khi nói tới.
- Mình: **2/6**.
- **Quy tắc:** Nói số liệu nào → hiện số liệu đó full-frame.

### Sửa 3: Cắt chậm hơn (Độ chắc: Thấp–Trung)
- Đối thủ: `1 / 4 / 4` cut trong `0–10s / 10–30s / 30–60s` (giữ cảnh 6–10 giây, zoom chậm 3–7%).
- Mình: `4.5 / 10 / 12` cut (mỗi ~2 giây).
- Giữ cảnh lâu hơn + drift/zoom chậm thay vì cắt liên tục.

### Sửa 4: Giới hạn footage AI ≤60–70% (Độ chắc: Thấp)
- Xen kẽ bảng dữ liệu, biểu đồ, screen recording, ảnh thực.

### Sửa 5: 6 giây im lặng có nhịp trong thân video (Độ chắc: Thấp)
- Làm mờ màn hình, chữ key takeaway kiểu typewriter, chỉ nhạc nền — tạo "beat nghỉ".

## 6 Mẫu Hook đối thủ (T1–T6)

| Mẫu | Tỷ lệ | Mô tả | Ví dụ |
| :--- | :--- | :--- | :--- |
| T1 | 29% | Cảnh cụ thể ngôi thứ 2 | "Bạn có hay nằm mơ thấy mình rơi?" |
| T2 | 19% | Phán quyết + đếm mục | "5 dấu hiệu bạn là người nhạy cảm cao" |
| T3 | 19% | Kết quả/trích dẫn trước, lý do sau | "97% người thông minh đều có thói quen này" |
| T4 | 14% | Câu hỏi A hay B | "Bạn thích ở một mình hay sợ cô đơn?" |
| T5 | 10% | Title card + gọi tên tuổi/nhóm | "Dành cho ai sinh từ 1990–2000" |
| T6 | 5% | Thí nghiệm cho người xem | "Nhắm mắt lại 10 giây, nghĩ về..." |

## Quy trình viết Hook 30 giây

1. **Lên kế hoạch 4 khung:** `0–3s / 3–10s / 10–20s / 20–30s`.
2. **Chọn mẫu T1–T6** phù hợp với tiêu đề.
3. **Viết 3–5 bản hook** khác nhau.
4. **Kiểm tra tắt tiếng (mute-check):** Xem video không âm thanh — chữ trên màn hình có truyền đạt đủ ý chính không?
5. **Chọn bản mạnh nhất**, chạy `hookscore.py` để tham khảo thêm.

## Độ dài tối ưu

- **Video dài:** 11–12 phút (~3.400 ký tự) > 15.5 phút (4.667 ký tự, retention kém hơn đáng kể).
- **Shorts:** 25–45 giây. Tỷ lệ xem trung bình ≥70% là mục tiêu.

## Đầu ra

- Kịch bản hook 30–60 giây (đúng mẫu T1–T6, đúng 4 quy tắc).
- Checklist 5 bản sửa hình ảnh (đánh dấu Đã/Chưa cho từng video).
- Gợi ý cắt dựng: nhịp `1/4/4` + text overlay + số liệu full-frame.

## Cổng

Skill này viết hook và gợi ý dựng hình. Không tạo video hoàn chỉnh, không đăng bài.
