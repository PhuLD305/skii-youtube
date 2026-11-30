---
name: yt-economics
description: >-
  Làm video kinh tế: lấy số liệu World Bank, quy đổi theo lạm phát và tỷ giá đúng năm, GDP danh
  nghĩa/thực/PPP/bình quân đầu người, tăng trưởng kép, biểu đồ không gây hiểu nhầm, kể chuyện bằng
  cơ chế và động lực, giới hạn khi nói về đầu tư. Dùng khi video về GDP, lạm phát, tỷ giá, giá cả,
  thương mại, FDI, việc làm, bất động sản, chứng khoán, "vì sao nước X giàu/nghèo".
---
# yt-economics

Đọc cùng `yt-research` (nguồn, claims, `chart.py`) và `yt-script`.

```bash
python3 econ.py list                                                   # các chỉ số có sẵn
python3 econ.py wb gdp_pc --countries VNM,THA,IDN,PHL --from 1990 -o gdp_pc.csv
python3 econ.py wb inflation --countries VNM --from 1986 -o cpi.csv
python3 econ.py real 15000 --year 2000 --to 2023 --country VNM         # 15.000đ năm 2000 bằng bao nhiêu hôm nay
python3 econ.py fx 2.5e15 --year 2010                                  # đồng -> USD theo tỷ giá NĂM 2010
python3 econ.py cagr 98.8 4717 --years 1990-2024
python3 ../yt-research/chart.py line gdp_pc.csv --title "..." --source "World Bank WDI (NY.GDP.PCAP.CD)" \
    --highlight "Việt Nam" --marker-year "1986=Đổi Mới,2007=WTO" --animate 6
```

`econ.py wb` in một bảng tóm tắt (đầu, cuối, gấp bao nhiêu lần, %/năm, đỉnh, năm thiếu dữ liệu) và
ghi CSV; không cần đọc cả bảng số vào context.

## Những chỗ hay sai nhất

| Sai | Đúng |
|---|---|
| So tiền của năm 2000 với hôm nay bằng số danh nghĩa | Quy về cùng một năm giá: `econ.py real` |
| Đổi tiền đồng năm cũ sang USD bằng tỷ giá hôm nay | Tỷ giá bình quân của **chính năm đó**: `econ.py fx` |
| So GDP tổng giữa nước 100 triệu dân và nước 5 triệu dân | Bình quân đầu người khi nói về mức sống |
| So mức sống bằng USD tỷ giá thị trường | PPP (`gdp_pc_ppp`) khi so mức sống; USD thị trường khi so quy mô, sức mua hàng nhập khẩu |
| "Lãi suất tăng 2%" khi từ 4% lên 6% | Tăng 2 **điểm phần trăm** (tức tăng 50%) |
| "GDP tăng 8%" của một quý | Nói rõ so với cùng kỳ năm trước hay quý trước |
| Năm sau dịch tăng trưởng cao = bùng nổ | Hiệu ứng nền thấp: so với năm trước dịch |
| Thâm hụt thương mại = "mất tiền" | Là chênh lệch xuất - nhập; tốt hay xấu tùy nguồn tài trợ và dùng vào đâu |
| Trung bình thu nhập | Trung vị khi phân phối lệch (thu nhập, giá nhà) |
| A tăng cùng lúc B tăng nên A gây ra B | Tương quan; nói nhân quả cần nghiên cứu có thiết kế cho điều đó |
| CAGR 12%/năm = năm nào cũng tăng 12% | CAGR che đường đi: khủng hoảng rồi phục hồi cho ra cùng con số |

Viết con số cho người nghe: "khoảng 4.700 USD một người một năm", không "4.716,66". Tiền đồng lớn:
"nghìn tỷ đồng", và luôn kèm năm: "450 nghìn tỷ đồng (giá năm 2023)".

## Nguồn số liệu

- **Việt Nam**: Cục Thống kê - Bộ Tài chính (trước đây là Tổng cục Thống kê; nso.gov.vn): GDP, CPI,
  dân số, lao động, niên giám. Ngân hàng Nhà nước (sbv.gov.vn): tỷ giá trung tâm, lãi suất điều
  hành. Hải quan: xuất nhập khẩu theo mặt hàng, thị trường. Bộ Tài chính: thu chi, nợ công.
- **Quốc tế**: World Bank WDI (`econ.py`, dễ so sánh giữa nước), IMF World Economic Outlook (dự
  báo, cập nhật tháng 4 và 10), OECD, UN Comtrade (thương mại song phương), ILO (lao động), Our
  World in Data (CC BY, có sẵn biểu đồ để tham khảo).
- **Dài hạn lịch sử**: Maddison Project (GDP bình quân từ nhiều thế kỷ trước), Penn World Table.
- Số chính thức Việt Nam và World Bank có thể khác nhau (năm gốc, phương pháp, điều chỉnh). Chọn
  một nguồn cho một biểu đồ; khi nêu số "chính thức" của Việt Nam, dùng số của Cục Thống kê.
- Đài Loan không có trong WDI: dùng IMF WEO hoặc cơ quan thống kê Đài Loan.
- Số **dự báo** (IMF, World Bank) nói là dự báo, vẽ nét đứt (`--note "2025 là dự báo"`).

## Kể chuyện kinh tế

- **Cơ chế, không phải con số.** Một video = một cơ chế: "vì sao lạm phát ăn vào tiền tiết kiệm",
  "vì sao FDI đổ vào Bắc Ninh". Con số chỉ là bằng chứng cho cơ chế.
- **Đi từ cái cụ thể**: giá một bát phở, một tháng lương công nhân, một container hàng; rồi mới
  lên tổng thể. `econ.py real` cho phép nói "bát phở 15.000đ năm 2000 bằng khoảng 57.000đ tiền hôm
  nay" (ghi rõ chỉ số CPI dùng).
- **Ai được, ai mất, ai trả**: mọi chính sách đều có người hưởng lợi và người chịu chi phí. Nêu cả hai.
- **Động lực**: người, doanh nghiệp, nhà nước phản ứng với động lực. Giải thích hành vi bằng động
  lực thay vì bằng "tham lam" hay "ngu ngốc".
- **Phản biện mạnh nhất**: trước khi kết luận, nêu lập luận mạnh nhất của phía ngược lại.

## Biểu đồ kinh tế

- Tiền qua nhiều năm: dùng giá cố định (`gdp_pc_real`) hoặc ghi rõ "giá hiện hành" ở `--subtitle`.
- So nhiều nước: bình quân đầu người, cùng đơn vị, cùng nguồn.
- Tăng trưởng dài hạn (nhiều lần): `--log`, và nói "trục logarit: mỗi vạch là gấp đôi/gấp mười".
- Mốc chính sách: `--marker-year "1986=Đổi Mới"`; đừng ngụ ý mốc đó là nguyên nhân duy nhất.
- Xếp hạng: `chart.py hbar --top 10`, đối tượng chính `--highlight`.

## Giới hạn pháp lý và chính sách

- **Không khuyến nghị mua/bán** cổ phiếu, coin, bất động sản cụ thể. Tư vấn đầu tư chứng khoán là
  nghiệp vụ cần giấy phép (Luật Chứng khoán 2019). Giải thích cơ chế, rủi ro, lịch sử; câu "đây
  không phải lời khuyên đầu tư" không biến một lời khuyên thành không phải lời khuyên.
- Không hứa lợi nhuận, không "chắc chắn tăng". YouTube gỡ nội dung lừa đảo tài chính, và hứa hẹn
  lợi nhuận là dấu hiệu nó tìm.
- Có tài trợ (sàn, app tài chính, khóa học): bật "Paid promotion" khi đăng và nói trong video.
- Dự báo vĩ mô của kênh là ý kiến: "mình nghĩ", kèm lý do, và nói điều gì sẽ chứng minh mình sai.

## Trước khi quay

- [ ] Mọi số tiền có năm và loại giá (hiện hành/cố định), mọi % rõ là % hay điểm %
- [ ] Đổi tiền đúng tỷ giá năm, so theo thời gian đã tính lạm phát
- [ ] Biểu đồ có nguồn, đơn vị, `--subtitle` ghi loại giá
- [ ] Không câu nào là lời khuyên mua/bán cụ thể
- [ ] `claims.py check` qua

## The gate

Không có gì ở đây đăng bài. Kết thúc bằng danh sách số còn thiếu nguồn hoặc thiếu năm, và câu hỏi:
**quay được chưa, hay còn số cần kiểm?**
