---
name: yt-geography
description: >-
  Làm video địa lý và mọi video cần bản đồ: vẽ bản đồ đúng chủ quyền Việt Nam (Hoàng Sa, Trường
  Sa, Biển Đông), phép chiếu và so sánh diện tích, khoảng cách đường chim bay, tên địa danh, nguồn
  dữ liệu bản đồ và giấy phép, kể chuyện "vì sao nơi này ở đây". Dùng khi video về quốc gia, vùng,
  sông núi, khí hậu, dân cư, biên giới, eo biển, tuyến đường, hoặc bất kỳ video nào có bản đồ.
---
# yt-geography

Đọc cùng `yt-research` (nguồn, claims) và `yt-script`. Video lịch sử cũng dùng skill này cho bản đồ.

```bash
python3 geo.py map --highlight VNM,LAO,KHM --title "Đông Dương" -o indochina.png
python3 geo.py map --extent sea --highlight VNM --cities "Hà Nội,Bangkok,Jakarta,Manila"
python3 geo.py map --extent 95,125,-2,25 --points "Eo Malacca=2.5,101.5" --route "Singapore>Hong Kong"
python3 geo.py map --extent world --highlight "Brazil,Việt Nam" --route "Hà Nội>Sao Paulo" --theme light
python3 geo.py map ... --size 1080x1920                # dọc, cho Shorts
python3 geo.py distance "Hà Nội" "TP.HCM"              # km đường chim bay
python3 geo.py area VNM JPN DEU                        # km² xấp xỉ, gấp bao nhiêu lần Việt Nam
```

Lần đầu tải dữ liệu Natural Earth (~18 MB) vào `~/.cache/yt-skills/geo`.

## Chủ quyền Việt Nam trên bản đồ (bắt buộc)

- `geo.py` dùng ranh giới **Natural Earth theo góc nhìn Việt Nam** (bộ `admin_0_countries_vnm`):
  Hoàng Sa, Trường Sa là lãnh thổ Việt Nam. Khung có Biển Đông thì tool tự ghi "QĐ. Hoàng Sa (Việt
  Nam)", "QĐ. Trường Sa (Việt Nam)", "BIỂN ĐÔNG"; khung chỉ có đất liền thì tự thêm ô inset chứa hai
  quần đảo. Không tắt (`--inset off`) trừ khi hai quần đảo đã có trong khung.
- **Mọi bản đồ lấy từ nơi khác** (stock footage, Google Earth/Maps, bản đồ của kênh khác, ảnh AI,
  infographic nước ngoài) phải kiểm tra trước khi dùng: nhiều bản đồ quốc tế để trống, ghi tranh
  chấp, hoặc vẽ "đường chín đoạn" ("đường lưỡi bò"). Có đường này thì **không dùng**, kể cả lướt qua.
- Gọi tên: "Biển Đông" (tiếng Anh: "East Sea"), "quần đảo Hoàng Sa", "quần đảo Trường Sa".
- Pháp luật Việt Nam xử phạt việc đăng bản đồ thể hiện sai chủ quyền (Grab bị phạt 60 triệu đồng
  năm 2023 vì bản đồ trong ứng dụng ghi sai). Đây là rủi ro thật cho kênh, không chỉ là chuyện tế nhị.
- Địa giới hành chính Việt Nam: từ 1/7/2025 còn 34 tỉnh/thành, bỏ cấp huyện (Nghị quyết
  202/2025/QH15). Bản đồ hay số liệu theo 63 tỉnh phải ghi "theo địa giới trước 7/2025".

## Phép chiếu và kích thước

- Bản đồ web (Mercator) phóng to diện tích theo 1/cos²(vĩ độ): ở vĩ độ 60° gấp 4 lần. Greenland trông
  bằng châu Phi nhưng châu Phi lớn hơn khoảng 14 lần. `geo.py --extent world` dùng phép chiếu Equal
  Earth (đúng diện tích) cho bản đồ thế giới.
- So sánh diện tích: `geo.py area` tính từ đa giác để kiểm tra nhanh ("Nhật Bản ≈ 1,13 lần Việt
  Nam"). Con số đọc trong video lấy từ nguồn chính thức, và nói rõ có tính mặt nước hay không.
- "Lớn nhất / dài nhất / cao nhất" phụ thuộc định nghĩa: sông dài nhất tính từ nguồn nào; nước lớn
  nhất theo diện tích đất hay tổng diện tích; độ cao so với mực nước biển hay từ chân núi. Nêu định nghĩa.
- Khoảng cách: `geo.py distance` là đường chim bay giữa tâm thành phố. Đường bộ, đường biển dài hơn;
  lấy từ nguồn khác và gọi đúng tên.

## Tên địa danh

- Địa danh nước ngoài: theo cách viết phổ biến của báo chí, sách giáo khoa tiếng Việt; Trung Quốc
  thường dùng Hán-Việt (Bắc Kinh, Thượng Hải, Quảng Châu), đa số nơi khác giữ tên gốc (Jakarta,
  Bangkok). Lần đầu nhắc, hiện tên gốc trên màn hình. Thống nhất một cách trong cả video.
- Địa danh trong nước: tên hiện hành sau sáp nhập 2025; nhắc tên cũ khi người xem quen tên cũ.

## Nguồn dữ liệu và giấy phép

| Nguồn | Dùng cho | Giấy phép |
|---|---|---|
| Natural Earth | ranh giới, thành phố, sông, biển (geo.py) | Phạm vi công cộng |
| OpenStreetMap | đường, chi tiết đô thị | ODbL: ghi "© OpenStreetMap contributors" |
| NASA (Earth Observatory, Blue Marble, Black Marble) | ảnh vệ tinh, ánh đèn ban đêm | Thường phạm vi công cộng; đọc hướng dẫn sử dụng media của NASA |
| Copernicus Sentinel, USGS Landsat | ảnh vệ tinh | Miễn phí, ghi "Contains modified Copernicus Sentinel data [năm]" / USGS |
| Google Earth / Maps | cảnh quay vệ tinh | Phải giữ logo, ghi nguồn theo Google Geo Guidelines; không dùng làm nội dung chính |
| GADM | ranh giới hành chính chi tiết | **Phi thương mại**: không dùng cho kênh kiếm tiền khi chưa xin phép |

Số liệu địa lý (dân số, diện tích, khí hậu): Cục Thống kê, World Bank (`../yt-economics/econ.py`),
Trung tâm Dự báo khí tượng thủy văn quốc gia (nchmf.gov.vn), NASA/NOAA cho khí hậu toàn cầu.

## Kể chuyện địa lý

- **Địa lý là nguyên nhân**: "vì sao thành phố này ở đây" (sông, cảng, đèo, eo biển), "vì sao nước
  này giàu khí đốt mà nghèo". Câu hỏi phải để bản đồ trả lời.
- **Bản đồ trước, lời sau**: hiện bản đồ, cho người xem 2 giây tự nhìn, rồi mới chỉ vào chỗ cần nhìn
  (`--highlight`, `--points`).
- **Đi từ xa đến gần**: thế giới → khu vực → nơi cần nói. Mỗi cấp một ảnh `geo.py`, nối bằng zoom
  khi dựng.
- **So sánh bằng thứ quen**: "rộng gấp 3 lần Việt Nam", "xa bằng Hà Nội - TP.HCM" (`geo.py area`,
  `geo.py distance`).
- Khí hậu, dân cư: một biểu đồ (`chart.py`), một ý. Bản đồ màu (choropleth) cần chú giải và nguồn.

## Trước khi quay

- [ ] Mọi bản đồ có Biển Đông thể hiện Hoàng Sa, Trường Sa thuộc Việt Nam; không có "đường chín đoạn"
- [ ] Bản đồ từ nguồn ngoài đã được xem kỹ từng khung
- [ ] Dòng nguồn bản đồ có trên hình
- [ ] "Lớn nhất / dài nhất" có định nghĩa và nguồn
- [ ] Tên tỉnh theo địa giới hiện hành
- [ ] `claims.py check` qua

## The gate

Không có gì ở đây đăng bài. Kết thúc bằng danh sách bản đồ đã tạo, các bản đồ ngoài cần kiểm, và
câu hỏi: **dùng các bản đồ này, hay chỉnh?**
