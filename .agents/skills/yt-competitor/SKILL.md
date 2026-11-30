---
name: yt-competitor
description: >-
  Phân tích nội dung kênh khác (đối thủ, kênh cùng ngách): số liệu (trung vị view, nhịp đăng, thời
  lượng, xu hướng, series, chủ đề ăn view/yếu, kiểu tiêu đề), so sánh nhiều kênh với kênh của bạn để
  tìm khoảng trống, và cách họ viết kịch bản (30 giây đầu, tốc độ nói, nhịp "nhưng", kêu gọi đăng ký,
  xưng hô) từ transcript. Dùng cho "phân tích kênh X", "đối thủ đang làm gì", "kênh này vì sao lên",
  "so sánh với kênh tôi", "học cách mở đầu của kênh khác".
---
# yt-competitor

```bash
python3 competitor.py collect @kenhA @kenhB @kenhC --mine @kenhcuaban -o work/research/comp.json
python3 competitor.py report work/research/comp.json                    # từng kênh
python3 competitor.py compare work/research/comp.json                   # đặt cạnh nhau + khoảng trống
python3 competitor.py transcripts work/research/comp.json --top 5 --contrast 3 --out work/research/comp_tx
python3 competitor.py scripts work/research/comp_tx                     # kịch bản: nhóm vượt trội vs nhóm yếu
```

Chỉ đọc trang công khai qua yt-dlp (không key, không đăng nhập). `collect` lấy 100 video dài và 50
Shorts mới nhất mỗi kênh trong vài giây; kênh đăng dày (tin tức) dùng `--limit 300` trở lên.

## Chọn kênh để phân tích

- 3-5 kênh **cùng tệp khán giả** với bạn (xem `channel.md`, `yt-audience`), không chỉ cùng chủ đề.
- Ưu tiên kênh **lớn hơn bạn 3-10 lần** và còn đang lên. Kênh khổng lồ thắng nhờ quy mô, bài học
  của họ ít áp dụng được cho kênh nhỏ.
- Luôn thêm `--mine` (kênh của bạn) để `compare` chỉ ra chủ đề họ làm tốt mà bạn chưa làm.

## Đọc phần số liệu (`report`, `compare`)

- **Bội số (x)** = view / trung vị view của chính kênh đó. x5 nghĩa là gấp 5 lần một video bình
  thường của kênh. So bội số giữa các kênh, không so view thô.
- Video dưới 14 ngày tuổi bị loại khỏi trung vị (chưa đủ view). Ngày đăng lấy từ "3 tuần trước"
  nên là **xấp xỉ**; view cũng là số làm tròn.
- **Thời lượng**: nhóm thời lượng nào có bội số cao. Kênh podcast thường x>1 ở nhóm 30p+.
- **Series/định dạng**: hashtag và phần sau dấu "|" trong tiêu đề (ví dụ "#HaveASip", "Kháng
  Thương"). Series có bội số cao là định dạng đã được khán giả chấp nhận.
- **Chủ đề ăn view / yếu**: cụm từ lặp lại trong tiêu đề (n ≥ 3) và bội số trung vị. Với kênh
  phỏng vấn, cụm từ thường là **tên khách mời**: đọc là "khách mời nào kéo view", không phải chủ đề.
- **Tiêu đề**: video có số / câu hỏi / ngoặc / IN HOA / "bạn" so với video không có. Đây là tương
  quan trong một kênh, không phải quy luật.
- **Xu hướng**: 10 video gần nhất so với 20 video trước. Giảm có thể do định dạng mới, mùa vụ hoặc
  thuật toán; đừng kết luận chỉ từ con số này.
- n nhỏ (3-5 video) là gợi ý, không phải bằng chứng. Nói rõ n khi trình bày.

## Đọc phần kịch bản (`transcripts`, `scripts`)

- `transcripts` lấy phụ đề của top video (bội số cao nhất) và vài video yếu nhất mỗi kênh làm đối
  chứng, cách nhau 10 giây. YouTube giới hạn tải phụ đề: bị chặn thì đợi 15-30 phút và chạy lại
  đúng lệnh đó, file đã có sẽ được bỏ qua. Khoảng 15-20 transcript mỗi lần là vừa.
- `scripts` so **nhóm vượt trội với nhóm yếu**:
  - 15 giây đầu: có câu hỏi, con số, gọi người xem không; có mở bằng chào hỏi/giới thiệu kênh không
  - tốc độ nói (từ/phút; tiếng Việt tính mỗi âm tiết là một từ; 150-200 là bình thường)
  - mật độ "nhưng/tuy nhiên" (bước ngoặt), câu hỏi, đánh số ý mỗi 10 phút
  - lần kêu gọi đăng ký đầu tiên ở bao nhiêu % thời lượng
  - xưng hô: tỉ lệ "bạn" so với "mình/tôi" (kể chuyện bản thân hay nói với người xem)
- Phụ đề tự động tiếng Việt **không có dấu câu** và hay sai tên riêng: số câu hỏi, độ dài câu kém tin
  cậy hơn các chỉ số khác. Khác biệt giữa hai nhóm đáng tin hơn con số tuyệt đối.
- Đọc phần "30 giây đầu" mà tool in ra, gọi tên kiểu mở đầu theo 21 công thức trong
  `../yt-script/hooks.json`. Cần xem sâu hơn thì `grep` đúng đoạn trong file .srt, **không đọc cả
  transcript** vào context (một video 60 phút là hàng chục nghìn từ).
- Video không có phụ đề thì bỏ qua. Không tải video của người khác về để tự chép lời.

## Kết quả giao cho người dùng

Ghi `work/research/<ngày>-doi-thu.md`:
1. Bảng so sánh các kênh (từ `compare`).
2. Mỗi kênh: 3 điều đang hiệu quả (series, chủ đề, thời lượng, kiểu tiêu đề), kèm n và bội số.
3. Kịch bản: nhóm vượt trội khác nhóm yếu ở điểm nào, kèm 2-3 câu mở đầu tiêu biểu đã gọi tên công thức.
4. Khoảng trống: chủ đề làm tốt ở kênh khác mà bạn chưa làm, lọc theo tệp khán giả và giọng của bạn (`voice.md`).
5. 3-5 ý tưởng video cụ thể cho kênh bạn → đưa sang `yt-script`, `yt-package`, `yt-plan`.
6. Những điều **không** nên bắt chước (cái họ thắng nhờ quy mô, khách mời nổi tiếng, ngân sách).

## Giới hạn

- Học **cấu trúc**, không chép **chữ**: không copy nguyên tiêu đề, thumbnail, kịch bản. Copy dễ
  dính bản quyền và chính sách reused content, và khán giả chung nhận ra ngay.
- Transcript của người khác chỉ dùng để nghiên cứu, không đăng lại, không trích dài.
- Số liệu nói video nào vượt trội, không nói **vì sao**. "Vì sao" là giả thuyết từ việc xem video, ghi rõ là giả thuyết.
- Muốn tìm video vượt trội của cả ngách (nhiều kênh nhỏ) thì dùng `yt-viral`; skill này đi sâu vào ít kênh.

## The gate

Không có gì ở đây đăng bài. Kết thúc bằng đường dẫn file báo cáo và câu hỏi: **làm ý tưởng nào trước?**
