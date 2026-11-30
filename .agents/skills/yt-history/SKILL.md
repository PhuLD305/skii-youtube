---
name: yt-history
description: >-
  Làm video lịch sử (Việt Nam và thế giới): chọn câu hỏi, cấu trúc kể chuyện nhân quả, phân biệt
  chính sử / dã sử / truyền thuyết, ngày tháng âm-dương, năm Can Chi, TCN, tên người tên đất, tránh
  sai niên đại, tư liệu ảnh và bản quyền, chủ đề nhạy cảm. Dùng khi kịch bản, ý tưởng hay câu hỏi
  là về lịch sử, triều đại, chiến tranh, nhân vật, sự kiện, "ngày này năm xưa".
---
# yt-history

Đọc cùng `yt-research` (nguồn, claims, bản quyền) và `yt-script` (hook, nhịp). Bản đồ: `yt-geography`.

```bash
python3 timeline.py canchi 938 1789 "40" "208 TCN"     # Can Chi, thế kỷ, cách nay bao nhiêu năm
python3 timeline.py between "111 TCN" 938              # khoảng cách qua mốc Công nguyên (không có năm 0)
python3 timeline.py between 1288 1300 --born 1228      # tuổi nhân vật lúc xảy ra sự kiện
python3 timeline.py check events.csv --script script.md  # mốc có nguồn chưa, kịch bản có năm nào "mồ côi"
```

## Câu hỏi, không phải bài giảng

Video lịch sử giữ người xem bằng một câu hỏi mở ở giây 15 và chỉ đóng ở cuối:
- **Vì sao**: "Vì sao một nước nhỏ đánh bại quân Nguyên ba lần?"
- **Làm sao biết**: "Làm sao ta biết trận Bạch Đằng 938 diễn ra như thế?" (đưa người xem vào nguồn sử)
- **Điều gì xảy ra nếu** (phản thực tế): chỉ dùng để làm rõ cái đã xảy ra, không viết tiểu thuyết.
- **Dấu vết hôm nay**: một địa danh, món đồ, tên đường còn lại và câu chuyện phía sau.

Tránh tiêu đề/hook "sự thật bị che giấu", "điều sách giáo khoa không dạy" trừ khi có nguồn A cho
điều đó. Lời hứa này vừa dễ sai vừa dễ bị coi là xuyên tạc.

## Cấu trúc nhân quả

1. **Mở bằng một cảnh** (người, nơi, thời điểm cụ thể) ngay trước bước ngoặt, không mở bằng bối cảnh.
2. **Bối cảnh tối thiểu**: chỉ những gì cần để hiểu cảnh mở. Mỗi năm, mỗi tên phải "làm việc".
3. **Xương sống "nhưng / vì thế"**: mỗi nhịp thay đổi tình thế. Chuỗi "rồi... rồi..." là liệt kê,
   người xem rời đi ở đó.
4. **Bước ngoặt** → **hệ quả** → **nối về hôm nay** (vì sao người xem năm nay nên quan tâm).
5. Mỗi nhịp có `[ON SCREEN: ...]`: bản đồ thời đó, sơ đồ trận, dòng thời gian, ảnh tư liệu có nguồn.

Tối đa ~5 nhân vật có tên trong một video 10 phút; người xem không nhớ hơn. Gọi một người bằng một
tên duy nhất suốt video.

## Nguồn sử

- **Sử liệu gốc (hạng A, nhưng phải đọc có phê phán)**: Đại Việt sử ký toàn thư, Khâm định Việt sử
  thông giám cương mục, Đại Nam thực lục, An Nam chí lược; sử Trung Hoa (Sử ký, Hán thư, Nguyên
  sử, Minh thực lục...); văn bản hành chính, châu bản; lưu trữ thuộc địa Pháp (ANOM, Aix-en-
  Provence); Trung tâm Lưu trữ quốc gia I-IV. Ghi rõ quyển/kỷ khi trích.
- **Nghiên cứu (hạng B)**: chuyên khảo của sử gia, tạp chí Nghiên cứu Lịch sử, sách của nhà xuất
  bản học thuật. Dùng để biết giới nghiên cứu đọc sử liệu ra sao.
- Sử cũ chép theo quan điểm triều đại viết ra nó, chép sau sự kiện hàng trăm năm, và hay phóng đại
  **quân số, thương vong**. Con số tiền hiện đại luôn nói kèm nguồn: "Toàn thư chép...", không nói
  như dữ kiện đo được. Có nghiên cứu phản biện con số đó thì nêu.
- **Chính sử ≠ dã sử ≠ truyền thuyết.** Lĩnh Nam chích quái, Việt điện u linh là truyền thuyết/
  thần tích: kể được, nhưng nói "tương truyền". Không trộn chi tiết truyền thuyết vào câu kể sự kiện.
- Hai nguồn mâu thuẫn (ví dụ sử Việt và sử Trung Hoa về cùng trận): nêu cả hai, nói ai chép gì.

## Ngày tháng, năm, tên

- **Âm lịch / dương lịch**: sử cũ chép ngày âm lịch. Nói rõ đang dùng lịch nào; quy đổi thì ghi
  "tức ngày ... dương lịch" và tra lịch vạn niên, không tự cộng một tháng. Cột `calendar` trong
  `events.csv` bắt buộc khi có ngày/tháng.
- **Can Chi** đổi năm ở Tết, không ở 1/1: sự kiện tháng 1-2 dương lịch có thể thuộc năm Can Chi
  trước. `timeline.py canchi` cảnh báo điều này.
- **TCN**: không có năm 0. Từ 111 TCN đến năm 938 là 1.048 năm, không phải 1.049. Thế kỷ XIX là
  1801-1900.
- **Niên hiệu, miếu hiệu, tên húy**: "Gia Long" là niên hiệu của Nguyễn Phúc Ánh; "Lý Thái Tổ" là
  miếu hiệu của Lý Công Uẩn. Giải thích một lần, rồi dùng một tên.
- **Quốc hiệu theo thời**: Đại Cồ Việt (968), Đại Việt (từ 1054), Việt Nam (1804)... Gọi đất nước
  bằng tên đúng thời kỳ, hoặc nói "vùng đất nay là Việt Nam".
- **Địa danh**: tên cổ kèm tên nay ("Thăng Long, nay là Hà Nội"). Từ 1/7/2025 Việt Nam còn 34
  tỉnh/thành và bỏ cấp huyện (Nghị quyết 202/2025/QH15): "nay thuộc tỉnh X" phải dùng tên sau sáp
  nhập; tài liệu cũ dùng ranh giới 63 tỉnh.

## Tránh sai niên đại (anachronism)

Kiểm tra trên mọi hình: biên giới trên bản đồ phải là biên giới **thời đó** (không dùng bản đồ hiện
đại cho thế kỷ XIII); trang phục, vũ khí, cờ, kiến trúc đúng thời; ảnh chụp chỉ có từ giữa thế kỷ
XIX, trước đó là tranh vẽ và phải gọi là tranh. Ảnh AI về nhân vật lịch sử: bật khai báo nội dung AI
khi đăng, ghi "Ảnh minh họa AI" trên màn hình, không gọi là chân dung.

## Tư liệu hình ảnh

- Dùng được cho kênh kiếm tiền: tranh/ảnh hết bảo hộ trên Wikimedia Commons (kiểm tra từng file),
  Library of Congress (nhiều bộ sưu tập phạm vi công cộng), NARA (tài liệu của chính phủ liên bang
  Mỹ), các bảo tàng có chương trình Open Access (Rijksmuseum, The Met, Smithsonian).
- **Cẩn thận**: Gallica (BnF) miễn phí cho mục đích phi thương mại, dùng thương mại phải xin giấy
  phép và trả phí; ảnh của TTXVN, báo chí, hãng tin có bản quyền; clip trên kênh YouTube khác (kể
  cả kênh "tư liệu") không phải phạm vi công cộng.
- Bản đồ thời kỳ: vẽ bằng `yt-geography` và tô vùng theo nguồn sử (ghi nguồn ranh giới), không chép
  bản đồ của kênh khác.

## Chủ đề nhạy cảm

- **Lịch sử cận - hiện đại Việt Nam, lãnh thổ, biển đảo**: Luật An ninh mạng 2018 cấm nội dung xuyên
  tạc lịch sử. Bám nguồn A, dùng cách gọi tên sự kiện như sách giáo khoa và văn bản chính thức,
  không suy diễn động cơ của cá nhân lãnh đạo. Bản đồ có Biển Đông phải thể hiện Hoàng Sa, Trường
  Sa thuộc Việt Nam (xem `yt-geography`).
- **Chiến tranh, thảm sát, nạn đói**: YouTube cho phép hình bạo lực có bối cảnh giáo dục/tư liệu,
  nhưng bối cảnh phải nằm *trong video* (lời dẫn, chú thích), không chỉ trong mô tả. Hình quá rợn
  bị giới hạn độ tuổi; chủ đề bi kịch thường bị giới hạn quảng cáo. Thumbnail và 8 giây đầu không
  dùng hình máu me. Tự khai báo mức phù hợp quảng cáo trung thực.
- **Biểu tượng cực đoan** (chữ thập ngoặc...): chỉ xuất hiện trong bối cảnh tư liệu, không làm
  thumbnail.
- Tôn giáo, dân tộc: mô tả, không phán xét; dùng tên gọi mà chính cộng đồng đó dùng.

## Trước khi quay

- [ ] Mọi mốc trong kịch bản nằm trong `events.csv` có nguồn; `timeline.py check --script` qua
- [ ] `claims.py check` qua (`yt-research`)
- [ ] Con số quân số/thương vong tiền hiện đại đều có "theo ..."
- [ ] Truyền thuyết được gọi là truyền thuyết
- [ ] Mỗi bản đồ, hình đúng thời kỳ; ảnh AI có nhãn
- [ ] `assets.md` có nguồn và giấy phép từng hình

## The gate

Không có gì ở đây đăng bài. Kết thúc bằng danh sách mốc/claim còn thiếu nguồn và câu hỏi:
**quay được chưa, hay còn chỗ cần tra?**
