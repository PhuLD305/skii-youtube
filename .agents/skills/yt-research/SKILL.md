---
name: yt-research
description: >-
  Nghiên cứu và kiểm chứng cho video dựa trên dữ kiện: phân hạng nguồn, sổ claims (mọi số, năm, xếp
  hạng, trích dẫn phải có nguồn trước khi quay), biểu đồ có ghi nguồn, bản quyền tư liệu, khối Nguồn
  cho mô tả. Dùng cho "kiểm tra số liệu", "nguồn ở đâu", "vẽ biểu đồ", "fact-check kịch bản", và mọi
  video lịch sử/kinh tế/địa lý/khoa học. / Sourcing, claims ledger, charts.
---
# yt-research

Nền chung cho `yt-history`, `yt-economics`, `yt-geography`, `yt-science`. Skill chủ đề nói *nội
dung nào cần đúng và đúng thế nào*; skill này là *quy trình* để mọi câu khẳng định có nguồn.

```bash
python3 claims.py extract script.md      # tìm mọi câu có số, năm, xếp hạng, trích dẫn -> script.claims.json
python3 claims.py check script.md        # cổng: exit 1 khi còn câu chưa có nguồn
python3 claims.py sources script.md      # khối "Nguồn" để dán vào mô tả
python3 chart.py line data.csv --title "..." --source "..." [--highlight X] [--animate 6]
python3 chart.py hbar ranking.csv --title "..." --source "..." --top 10 --size 1080x1920
```

## Quy trình

1. **Câu hỏi trước, chủ đề sau.** "Vì sao Việt Nam xuất khẩu cà phê nhiều thứ hai thế giới?" làm
   được video; "cà phê Việt Nam" thì không. Câu hỏi quyết định cần tìm nguồn gì.
2. **Đọc nguồn trước khi viết.** Ghi 3-8 nguồn chính vào `sources.md` cạnh kịch bản: tên, tác giả/
   cơ quan, năm, link, hạng. Viết kịch bản (`yt-script`) từ ghi chú này, không từ trí nhớ của model.
3. **`claims.py extract`** sau bản nháp đầu. Điền `source`, `url`, `tier`, `status` cho từng claim.
   Không tìm được nguồn thì `status: soften` (viết lại cho bớt chắc chắn) hoặc `cut`.
4. **`claims.py check`** phải qua trước khi quay. Sửa kịch bản thì chạy lại `extract`: claim cũ giữ
   nguồn, câu mới vào `todo`, câu đã sửa nhiều bị đánh dấu "re-check".
5. **`claims.py sources`** → dán vào mô tả (qua `yt-seo` / `meta.json`).

## Phân hạng nguồn

| Hạng | Là gì | Dùng thế nào |
|---|---|---|
| **A** | Gốc: cơ quan thống kê, văn bản luật, bài báo khoa học đã bình duyệt, sử liệu gốc, dữ liệu của chính tổ chức đo | Nêu thẳng, ghi tên trong video khi số liệu là trọng tâm |
| **B** | Thứ cấp tốt: sách chuyên khảo, giáo trình, bách khoa có biên tập, báo lớn dẫn nguồn gốc có tên | Được dùng; claim gây bất ngờ thì tìm thêm nguồn A |
| **C** | Chỉ để dẫn đường: Wikipedia, blog, diễn đàn, video khác, câu trả lời của AI | Không bao giờ đủ một mình. Theo chú thích của nó về nguồn A/B |

Quy tắc thêm:
- **Claim gây bất ngờ** ("lớn nhất", "đầu tiên", "chưa từng") cần 2 nguồn độc lập, hoặc 1 nguồn A.
  Hai bài báo cùng chép một thông cáo là MỘT nguồn.
- **Trích dẫn nguyên văn** cần nguồn gốc (tác phẩm, bài phát biểu, năm). Câu nói gán cho người nổi
  tiếng sai rất thường gặp; câu nào chỉ thấy trên mạng xã hội/trang "danh ngôn" thì cắt hoặc nói
  "câu thường được gán cho...". Quote Investigator (quoteinvestigator.com) là chỗ tra tốt cho tiếng Anh.
- **Số liệu có ngày**: ghi "truy cập YYYY-MM-DD" và năm của số liệu. "GDP 2023" khác "GDP mới nhất".
- **Không bịa nguồn.** Không có thì nói không có. Một nguồn sai còn tệ hơn không nguồn.
- **AI (kể cả chính agent này) không phải nguồn.** Mọi con số agent "nhớ" phải được tra lại.

## Viết cho đúng mức chắc chắn

| Bằng chứng | Cách nói |
|---|---|
| Đồng thuận, nhiều nguồn A | "X là...", "X đã được xác lập" |
| Một nguồn A, chưa ai phản bác | "theo [nguồn], X..." |
| Nguồn mâu thuẫn | "có hai cách giải thích...", nêu cả hai và ai nói gì |
| Suy luận của kênh | "mình cho rằng...", tách rõ khỏi dữ kiện |
| Truyền thuyết, giai thoại | "tương truyền", "giai thoại kể rằng" |

`claims.py` gắn cờ `certainty` cho các chữ "chứng minh", "chắc chắn", "gây ra": cần nguồn A hoặc
phải viết mềm lại.

## Biểu đồ (`chart.py`)

- CSV: cột đầu là năm hoặc danh mục, mỗi cột sau là một chuỗi. `econ.py wb ... -o file.csv` ra đúng dạng này.
- `--source` bắt buộc. `--subtitle` ghi đơn vị và giá (ví dụ "USD giá hiện hành").
- Cột luôn bắt đầu từ 0. Đường có thể không, nhưng trục được ghi số để thấy chỗ cắt.
- `--highlight` tô màu đối tượng chính, phần còn lại xám: khán giả nhìn đúng chỗ trong 2 giây.
- `--animate 6` ra MP4 vẽ dần (đường) hoặc mọc dần (cột), giữ khung cuối 2 giây; ghép bằng `yt-video concat`.
- `--size 1080x1920` cho Shorts. `--locale vi` (mặc định) viết 1.234,5.
- Một biểu đồ, một ý. Câu thoại lúc biểu đồ hiện phải nói đúng điều biểu đồ cho thấy.

## Hình ảnh, tư liệu và bản quyền

- Mỗi hình/clip tư liệu ghi vào `assets.md`: nguồn, giấy phép, tên tác giả cần ghi. Video có kiếm
  tiền là **sử dụng thương mại**.
- Phạm vi công cộng / CC0 / CC BY / CC BY-SA dùng được (BY phải ghi tên; BY-SA ghi tên và giữ giấy
  phép). **NC (phi thương mại)** không dùng cho kênh bật kiếm tiền.
- Wikimedia Commons: giấy phép từng file khác nhau, đọc trang file, không đọc trang bài viết.
- Ảnh, clip "trên mạng" không ghi nguồn: coi như có bản quyền.
- Chính sách YouTube **reused content**: ghép tư liệu của người khác mà ít bình luận, phân tích
  riêng thì không được kiếm tiền. Lời dẫn, lập luận và hình tự làm (bản đồ, biểu đồ) là phần "của
  mình". Chính sách **inauthentic content** (đổi tên từ "repetitious content" ngày 15/7/2025)
  loại các video sản xuất hàng loạt theo khuôn.
- **Ảnh/clip AI trông như thật** về người, sự kiện, địa điểm có thật phải bật khai báo nội dung
  AI/chỉnh sửa trong YouTube Studio khi đăng; nên ghi "Ảnh minh họa AI" trên màn hình. Không bao
  giờ đưa ảnh AI ra như ảnh tư liệu thật.

## The gate

Không có gì ở đây đăng bài. `claims.py check` qua mới quay; kết thúc mỗi lần chạy bằng danh sách
claim còn thiếu và câu hỏi: **tìm nguồn tiếp, viết mềm lại, hay cắt?**
