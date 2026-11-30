---
name: yt-science
description: >-
  Làm video khoa học và công nghệ: kiểm tra bài báo gốc (DOI, arXiv, PubMed, bị rút chưa, đã bình
  duyệt chưa, loại nghiên cứu), nói đúng mức chắc chắn, rủi ro tương đối và tuyệt đối, giải thích
  bằng ví von và thang đo, video review/công nghệ, chính sách y tế và an toàn của YouTube. Dùng khi
  video về vật lý, sinh học, y học, sức khỏe, vũ trụ, AI, công nghệ, sản phẩm, "các nhà khoa học
  phát hiện".
---
# yt-science

Đọc cùng `yt-research` (nguồn, claims, biểu đồ) và `yt-script`.

```bash
python3 sci.py doi 10.1016/S0140-6736(97)11096-0     # tạp chí, năm, loại, có bị RÚT không
python3 sci.py arxiv 2303.08774                      # preprint hay đã đăng
python3 sci.py pubmed 10.1056/NEJMoa2034577          # RCT? meta-analysis? quan sát?
python3 sci.py find "coffee mortality cohort"        # tìm bài gốc sau một tin báo
python3 sci.py scale 384400 km                       # đổi ra thứ người xem hình dung được
python3 sci.py calendar 66e6 --of 13.8e9             # "lịch vũ trụ": sự kiện rơi vào ngày nào
python3 sci.py calendar 300000 --of 4.54e9 --as day  # nếu lịch sử Trái Đất là 24 giờ
```

## Đi ngược về bài gốc

Tin "các nhà khoa học phát hiện" thường đi qua: bài báo → thông cáo báo chí của trường → báo nước
ngoài → báo Việt → mạng xã hội. Mỗi bước làm kết luận mạnh hơn. Luôn tìm tới bài báo:

1. Lấy DOI hoặc tên bài từ tin (hoặc `sci.py find`). Không tìm ra bài gốc thì không nói như dữ kiện.
2. `sci.py doi`: bị rút (retraction), có "expression of concern", hay chỉ là preprint?
3. Đọc **abstract và phần Methods**, không chỉ tiêu đề: người hay chuột hay tế bào? bao nhiêu người?
   có nhóm đối chứng không? đo cái gì?
4. Y sinh: `sci.py pubmed` cho loại nghiên cứu.
5. Tìm xem chuyên gia khác nói gì (bình luận trên tạp chí, Science Media Centre, bài tổng quan sau đó).

AI và tin học: nhiều kết quả quan trọng chỉ có trên arXiv hoặc kỷ yếu hội nghị (NeurIPS, ICML...),
Crossref tra không thấy. Kiểm tra trên trang hội nghị, Semantic Scholar hoặc Google Scholar.
"Technical report" của công ty là tài liệu tự công bố, không phải bình duyệt.

## Mức bằng chứng → cách nói

| Bằng chứng | Nói thế nào |
|---|---|
| Đồng thuận khoa học (IPCC, WHO, viện hàn lâm, nhiều meta-analysis) | "X là...", "khoa học đã xác lập" |
| Meta-analysis / systematic review tốt | "tổng hợp N nghiên cứu cho thấy..." |
| Một RCT lớn | "một thử nghiệm trên N người cho thấy..." |
| Nghiên cứu quan sát | "những người X thường Y hơn"; **không** nói "X giúp Y" |
| Trên động vật / tế bào | "trên chuột", "trong ống nghiệm"; nói rõ chưa biết ở người |
| Preprint | "một nghiên cứu chưa qua bình duyệt" |
| Một nghiên cứu duy nhất, kết quả bất ngờ | "nếu được xác nhận..."; nhắc rằng nhiều kết quả kiểu này không lặp lại được |

Chữ "chứng minh" gần như không bao giờ đúng ngoài toán học. `claims.py` gắn cờ chữ này.

## Con số trong khoa học

- **Rủi ro tương đối vs tuyệt đối**: "tăng 50% nguy cơ" có thể là từ 2 lên 3 trên 10.000 người. Luôn
  nói số tuyệt đối khi nói về sức khỏe.
- **Cỡ mẫu và khoảng tin cậy**: nghiên cứu 20 người khác nghiên cứu 200.000 người. Nói N.
- **Tương quan ≠ nhân quả**: biến gây nhiễu (người uống cà phê khác người không uống ở nhiều điểm).
- **Đơn vị**: SI, viết số kiểu Việt (3,14; 1.000.000). Số rất lớn/nhỏ: `sci.py scale` rồi chọn MỘT
  phép so sánh người xem từng thấy tận mắt (sân bóng, tòa Landmark 81, Hà Nội - TP.HCM).
- **Thang thời gian sâu**: `sci.py calendar` ("khủng long tuyệt chủng vào sáng 30/12 trên lịch vũ trụ").
- Mốc khoa học (tuổi vũ trụ 13,8 tỷ năm, tuổi Trái Đất 4,54 tỷ năm...) vẫn vào claims ledger với nguồn.

## Giải thích

- **Nói thẳng quan niệm sai trước, rồi sửa.** Nghiên cứu tiến sĩ của Derek Muller (Veritasium) cho
  thấy video nêu và bác bỏ quan niệm sai giúp người xem học được nhiều hơn video chỉ giảng đúng.
- **Ví von có giới hạn**: dùng ví von, rồi nói chỗ nó sai ("nguyên tử không thật sự là hệ Mặt Trời
  thu nhỏ, vì...").
- **Một ý lớn một video.** Cần hai khái niệm nền thì giải thích chúng trước, mỗi cái một nhịp.
- **Cho thấy, đừng chỉ kể**: thí nghiệm, mô phỏng, sơ đồ, biểu đồ dữ liệu thật (`chart.py`). Hình
  minh họa AI về hiện tượng khoa học phải đúng khoa học; ảnh "thật" của vũ trụ lấy từ NASA/ESA và ghi
  là ảnh thật hay ảnh minh họa.
- Thừa nhận điều chưa biết. "Khoa học chưa có câu trả lời" là một kết thúc hợp lệ.

## Video công nghệ và review

- Thông số lấy từ datasheet / trang chính thức của hãng, ghi ngày truy cập. Tin rò rỉ (leak) gọi là
  tin đồn, nêu nguồn đồn.
- Benchmark: ghi máy, phiên bản phần mềm, nhiệt độ phòng, chế độ điện; chạy nhiều lần, báo trung
  bình. Kết quả không lặp lại được thì không dùng.
- Máy được hãng gửi, tài trợ, link affiliate: nói trong video và bật "Paid promotion" khi đăng.
- So sánh giá: ghi thị trường, ngày, có hay không có thuế/khuyến mãi.

## Chính sách và an toàn

- **Thông tin sai lệch về y tế**: YouTube gỡ nội dung mâu thuẫn với hướng dẫn của cơ quan y tế địa
  phương hoặc WHO về phòng, điều trị, chẩn đoán (vắc-xin, "chữa ung thư bằng..."). Video sức khỏe
  bám nguồn WHO, Bộ Y tế, hướng dẫn lâm sàng; không khuyên bỏ thuốc, không thay lời bác sĩ.
- **Hành vi nguy hiểm**: thí nghiệm hóa học, điện, lửa, độ cao có thể bị gỡ hoặc giới hạn độ tuổi.
  Làm trong điều kiện an toàn, nói rõ "không làm theo ở nhà", không hướng dẫn chế tạo thứ gây hại.
- **Quảng cáo thực phẩm chức năng** ở Việt Nam phải có câu "Thực phẩm này không phải là thuốc, không
  có tác dụng thay thế thuốc chữa bệnh". Nhận tài trợ loại này thì kiểm tra giấy phép quảng cáo của nhà tài trợ.

## Trước khi quay

- [ ] Mỗi nghiên cứu được nhắc đã qua `sci.py doi` / `arxiv` / `pubmed`; không bài nào bị rút
- [ ] Cách nói khớp loại nghiên cứu (bảng trên); không còn "chứng minh" thừa
- [ ] Sức khỏe: có số tuyệt đối, có N, không khuyên thay điều trị
- [ ] Ví von có câu nói giới hạn
- [ ] `claims.py check` qua

## The gate

Không có gì ở đây đăng bài. Kết thúc bằng danh sách nghiên cứu đã kiểm (loại, trạng thái) và câu
hỏi: **quay được chưa, hay còn bài cần đọc?**
