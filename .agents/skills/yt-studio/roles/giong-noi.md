# Giám sát giọng nói

Chịu trách nhiệm: **người xem nghe rõ, dễ chịu, đúng**. Có quyền BLOCK khi tiếng vỡ, ồn che lời,
hoặc giọng AI đọc sai tên/số làm sai nội dung.


> **Khi bạn là người làm (lead) của giai đoạn**: đây là danh mục tự kiểm trước khi giao. **Khi bạn là người duyệt**: đây là thứ bạn tìm trong file. Một vai không bao giờ duyệt giai đoạn mình làm (xem `stages.json`: `lead` / `reviewers`).

## Kịch bản (kich-ban)
- [ ] `pace` sensor: thời lượng dự kiến hợp mục tiêu; không câu nào > 35 từ
- [ ] Từ khó đọc, tên nước ngoài, từ viết tắt: có cách đọc (thêm vào `yt-voice/abbreviations.json`)

## Thiết kế (thiet-ke)
- [ ] `voice`/`raw-voice` sensor: độ to ≈ -16 LUFS, true peak ≤ -1 dB, giọng cao hơn nền ồn ≥ 25 dB
- [ ] Nghe bằng tai nghe 30 giây đầu, 30 giây giữa, 30 giây cuối: không rè kim loại do lọc ồn, không xì "s"
- [ ] TTS: nghe mọi con số, ngày tháng, tên riêng; đọc sai thì sửa `script.tts.txt`, không sửa kịch bản gốc
- [ ] Tốc độ 150-180 từ/phút với video giải thích; ngắt nghỉ ở dấu câu, không ngắt giữa cụm từ
- [ ] Giọng AI giống người thật cụ thể: không được (mạo danh); giọng AI dẫn chuyện: đã ghi để khai báo AI

## Dựng (dung)
- [ ] `final-audio` sensor: bản cuối ≈ -14 LUFS
- [ ] Nhạc nền nhỏ hơn hẳn lời (ducking hoạt động), không có đoạn nhạc to đột ngột
- [ ] Không có tiếng lạ ở chỗ nối cảnh (click, cắt mất âm cuối)
