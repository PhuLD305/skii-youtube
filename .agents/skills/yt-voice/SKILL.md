---
name: yt-voice
description: >-
  Giọng đọc: kiểm file thu âm (độ to, vỡ tiếng, ồn, tốc độ), làm sạch (lọc ồn, giảm xì, nén, -16
  LUFS), và chuẩn bị kịch bản cho TTS tiếng Việt (số, ngày, đơn vị, viết tắt thành chữ). Dùng cho "lọc
  ồn", "giọng bị rè", "chuẩn bị kịch bản cho giọng AI", "TTS đọc sai số". / Narration recording and
  TTS prep.
---
# yt-voice

```bash
python3 voice.py analyze voice.wav [--srt voice.vi.srt]  # độ to, đỉnh, giọng/nền ồn, ngắt nghỉ, tốc độ
python3 voice.py clean voice.wav [--preset light|standard|heavy]   # -> voice.clean.wav
python3 voice.py prep script.md [--south]                # -> script.tts.txt cho TTS
python3 voice.py pace script.md --wpm 160                # thời lượng dự kiến, câu quá dài
```

## Thu âm

- Thu ở phòng nhiều đồ vải (rèm, chăn), tắt quạt và điều hòa, micro cách miệng 10-15 cm, đỉnh
  khoảng -12 dB (không chạm 0).
- `analyze` báo **giọng cao hơn nền ồn bao nhiêu dB**: ≥ 40 là tốt, 25-40 cần `clean`, dưới 25 nên thu
  lại. Lọc ồn không cứu được file quá ồn: nó làm giọng "rè kim loại".
- `clean` đo nền ồn trước rồi chỉnh bộ lọc theo đó. `standard` cho phòng bình thường; `light` khi file
  đã sạch; `heavy` cho phòng ồn (mạnh tay hơn, nghe lại kỹ). Đo trên giọng mẫu có ồn hồng:
  giọng/nền từ 30 lên 42 dB (standard) và 63 dB (heavy).
- Luôn nghe lại bằng tai nghe trước khi dùng. File gốc không bị ghi đè.

## Kịch bản cho giọng AI (TTS)

`prep` đổi những thứ TTS hay đọc sai thành chữ:
- số: 1945 → "một nghìn chín trăm bốn mươi lăm", 4.717 → "bốn nghìn bảy trăm mười bảy", 7,5% →
  "bảy phẩy năm phần trăm"; quy tắc mốt/lăm/tư/lẻ (`--south` dùng "linh")
- ngày giờ: 2/9/1945 → "ngày hai tháng chín năm ...", 30/4 → "ngày ba mươi tháng tư", 8:30 → "tám giờ ba mươi phút"
- thế kỷ XIX → "thế kỷ mười chín", 208 TCN → "... trước Công nguyên", 1945-1975 → "... đến ..."
- đơn vị và tiền: km, kg, ha, °C, %, USD, đ, $5
- viết tắt trong `abbreviations.json` (TP.HCM, GDP, WHO, ASEAN...). Tool liệt kê các chữ viết tắt
  còn lại; thêm cách đọc vào file đó.
- bỏ `[ON SCREEN: ...]`, tiêu đề markdown.

Nghe thử bản TTS ở các tên riêng, từ tiếng Anh và số liệu; sửa trong `script.tts.txt`, không sửa
kịch bản gốc (kịch bản gốc vẫn là thứ `claims.py` kiểm).

## Tốc độ

- Tiếng Việt: khoảng 150-180 âm tiết/phút cho video giải thích. Trên 200 người xem mới khó theo; dưới
  120 thì buồn ngủ.
- Câu trên 35 từ: TTS ngắt sai chỗ, người đọc hụt hơi. `pace` liệt kê để tách câu.

## Giọng AI và chính sách

Giọng AI nghe như người thật đang nói điều họ không nói (giả giọng người nổi tiếng) phải khai báo
nội dung AI và có thể vi phạm chính sách mạo danh. Giọng đọc AI dẫn chuyện thông thường cũng nên đặt
`ai_content` theo `yt-policy`. Video chỉ có ảnh AI cộng giọng máy đăng hàng loạt có rủi ro
"inauthentic content".

## The gate

Chỉ tạo file mới. Kết thúc bằng các chỉ số và câu hỏi: **dùng bản đã làm sạch, hay thu lại?**
