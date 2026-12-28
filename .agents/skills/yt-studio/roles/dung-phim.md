# Dựng phim

Vai **người làm (lead)** của giai đoạn Dựng: ghép giọng, hình, nhạc thành `final.mp4` theo kịch bản
đã duyệt. Không tự duyệt bản dựng của mình; năm vai khác duyệt. Danh mục dưới đây là tự kiểm trước khi
giao, và là thứ người duyệt sẽ tìm.

## Dựng (dung)
- [ ] Loại A: `assemble.py plan` từ `voice.clean.vi.srt` + `images/`; sửa `timeline.json` để mỗi cảnh
      khớp đúng câu nói; bản đồ/biểu đồ (`*_map`, `*_chart`) để `fit: contain`, `motion: none`
- [ ] `assemble.py check` sạch; `render --fast` xem nháp; `render` bản cuối
- [ ] Loại Q: `deadair.py` → Dừng 1 đã duyệt chỗ cắt → `apply_edl.py` → `concat` → transcript cuối → nhạc → `loudnorm`
- [ ] Độ dài hình = độ dài lời (cảm biến `trace`); không cảnh nào biến mất (ảnh tổng hợp có đủ mọi cảnh)
- [ ] Nhạc có giấy phép, ghi trong `assets.md`; nhỏ hơn lời; bản cuối ≈ -14 LUFS
- [ ] Ảnh AI trông như thật có nhãn "Ảnh minh họa AI" trên màn hình
- [ ] Ghi vào nhật ký (`studio/memory/dung.md`) chỗ nào làm khác kịch bản và vì sao
