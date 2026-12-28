---
name: yt-story
description: >-
  Kiểm kịch bản đã viết xong xem có giữ chân người xem không, TRƯỚC khi quay: mở đầu có chào hỏi thừa
  không, 15 giây đầu có xác nhận lời hứa của tiêu đề không, bao lâu không đổi hình, bước ngoặt, câu hỏi
  mở rồi có trả lời không, câu dài, tường con số, lời kêu gọi đặt sớm. Dùng cho "kịch bản này ổn
  chưa", "review kịch bản", "video có bị chán không", "kiểm trước khi quay". Viết kịch bản mới:
  yt-script. Đọc retention sau khi đăng: yt-retention.
---
# yt-story

```bash
python3 story.py check work/x/script.md --title "Vì sao Ngô Quyền thắng ở Bạch Đằng?"
python3 story.py check script.md --title "..." --wpm 170 --target-min 8
python3 story.py check script.md --title "..." --bench work/research/comp_tx    # so với video top của đối thủ
```

Đọc kịch bản dạng `yt-script` viết ra: lời nói, thẻ `[ON SCREEN: ...]`, tiêu đề `#`/`##` làm chương.
Thời gian ước tính từ số từ (mặc định 160 từ/phút; tiếng Việt mỗi âm tiết một từ). Exit code 1 khi có lỗi (FAIL).

## Kiểm gì (và vì sao)

| Nhóm | Kiểm | Vì sao |
|---|---|---|
| Mở đầu | không chào hỏi/giới thiệu kênh trong 30 giây; có câu hỏi/số/"bạn" trong 15 giây; điểm hookscore; 15 giây đầu nhắc từ khóa của tiêu đề | người bấm vì tiêu đề; chào hỏi là nguyên nhân phổ biến nhất của "vách đá" ở giây 30 |
| Nhịp hình ảnh | hình đầu ≤ 5 giây; trung vị giữa các hình ≤ 8 giây; đoạn dài nhất không đổi hình ≤ 14 giây; ≥ 4 cảnh/phút; chương dài mà ít hình | không có gì để nhìn thì đó là podcast |
| Căng thẳng | ≥ 0,8 bước ngoặt ("nhưng", "vậy mà") mỗi phút; có câu hỏi mở trong 40% đầu; câu hỏi đó có câu trả lời ở 40% cuối | vòng lặp mở là lý do ở lại; chuỗi "rồi... rồi..." là liệt kê |
| Dễ hiểu | câu ≤ 35 từ; ≤ 6 con số trong 100 từ; không lặp một cụm từ ≥ 4 lần; ≤ 7 câu cần nguồn mỗi phút | tai không đọc lại được, giọng AI ngắt sai ở câu dài |
| Lời hứa và kết | phần kết nhắc/trả lời điều tiêu đề hứa; kêu gọi đăng ký lần đầu sau 25%; kết bằng ý cuối + việc cụ thể | video quên lời hứa của mình thì người xem biết ngay |

Mỗi dòng ghi số đo, ngưỡng và cách sửa, kèm số dòng trong kịch bản. Không có điểm tổng: đạt hết vẫn có
thể nhàm, vì tool không đo được ý tưởng hay độ thật.

## Quy trình

1. `yt-script` viết bản nháp → `story.py check`.
2. Sửa các FAIL, rồi các WARN có số dòng. Cảnh báo sai được phép bỏ qua (ví dụ cố ý bỏ lửng một câu hỏi);
   nói rõ là bỏ có chủ ý.
3. Chạy lại tới khi hết FAIL. Sau đó `yt-research/claims.py check` (nguồn), `yt-voice prep` (nếu dùng TTS).
4. Đọc to kịch bản một lần. Chỗ nào bạn vấp là chỗ người xem sẽ rời đi.
5. Sau khi đăng, so với thật: `yt-analytics video ID --retention` → `yt-retention`. Nếu retention xấu ở
   chỗ tool đã cảnh báo, ngưỡng đúng; nếu xấu ở chỗ tool cho qua, ghi lại để chỉnh ngưỡng.

## `--bench`

Với thư mục transcript của `yt-competitor transcripts`, tool in tốc độ nói, bước ngoặt/phút, câu hỏi/phút
của video **top** của đối thủ cạnh số của bạn. Dùng để định hướng, không để bắt chước: nếu kênh top
nói 190 từ/phút còn bạn 140, hỏi xem có phải bạn đang kéo dài chỗ nào không.

## Giới hạn

- Heuristic từ khóa tiếng Việt. "Trả lời câu hỏi" được đo bằng từ trùng và cụm "câu trả lời/bởi vì...",
  nên có thể báo sai khi bạn trả lời bằng cách nói khác.
- Thẻ `[ON SCREEN]` được coi là hình xuất hiện khi dòng chứa nó bắt đầu.
- Đúng/sai của nội dung không nằm ở đây: `yt-research` và `yt-policy`.

## The gate

Chỉ đọc kịch bản, không sửa. Kết thúc bằng số FAIL/WARN và câu hỏi: **sửa theo các cảnh báo, hay giữ
nguyên chỗ nào có chủ ý?**
