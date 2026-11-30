---
name: yt-analytics
description: >-
  Kéo số liệu kênh của chính người dùng qua YouTube Analytics API và Reporting API: tổng kênh so với
  kỳ trước, từng video (view, giờ xem, AVD%, sub, nguồn traffic, thiết bị), đường giữ chân cho
  yt-retention, impressions và CTR theo nguồn, tiến độ điều kiện kiếm tiền (YPP). Dùng cho "số liệu
  kênh", "video này thế nào", "CTR bao nhiêu", "impressions", "bao giờ bật kiếm tiền", hoặc khi
  yt-diagnose / yt-publish / yt-retention cần số thật thay vì số chép tay.
---
# yt-analytics

```bash
python3 analytics.py auth                       # một lần, tài khoản sở hữu kênh, chỉ quyền đọc
python3 analytics.py channel --days 28          # tổng kênh so với 28 ngày trước đó
python3 analytics.py videos --days 28 --top 20  # bảng từng video
python3 analytics.py video VIDEO_ID             # một video: theo ngày, nguồn traffic, thiết bị
python3 analytics.py video VIDEO_ID --retention work/<slug>/retention.csv
python3 analytics.py ypp                        # tiến độ YPP (hiện tại và mức mới từ 1/2/2027)
python3 analytics.py reach setup                # một lần: bật báo cáo impressions/CTR
python3 analytics.py reach fetch                # tải báo cáo về (chạy lại mỗi vài ngày)
python3 analytics.py reach VIDEO_ID             # impressions, CTR, theo nguồn
```

## Setup (một lần)

1. Dùng lại project Google Cloud và file `~/.config/yt-upload/client_secret.json` của `yt-upload`.
2. Trong project đó bật thêm **YouTube Analytics API** và **YouTube Reporting API**.
3. `python3 analytics.py auth`. Token riêng, chỉ đọc: `~/.config/yt-upload/token_analytics.json`.
4. `python3 analytics.py reach setup` ngay hôm nay. Báo cáo impressions chỉ có **từ khoảng 30 ngày
   trước ngày setup trở đi**; bật càng sớm càng có nhiều lịch sử.

## API lấy được gì và không lấy được gì

| Cần | Nguồn | Ghi chú |
|---|---|---|
| View, giờ xem, AVD, AVD%, sub, like, bình luận, chia sẻ | Analytics API | trễ 2-3 ngày |
| Nguồn traffic, thiết bị, quốc gia | Analytics API | |
| Đường giữ chân (retention) | Analytics API (`--retention`) | cần đủ view; ra CSV cho `yt-retention/retention.py` |
| **Impressions, CTR** | **Reporting API** (`reach`) | file hằng ngày; file đầu khoảng 48 giờ sau setup |
| Số giờ thứ 13 sau khi đăng (`yt-publish`) | **chỉ Studio**, bảng thời gian thực | API không có dữ liệu thời gian thực |
| Doanh thu | Analytics API (quyền khác) | chưa làm trong tool này |

Các ngày gần nhất còn thay đổi vài ngày sau. Khi so sánh, bỏ 3 ngày cuối.

## Nối với các skill khác

- **`yt-diagnose`**: lấy impressions, CTR theo nguồn (`reach VIDEO_ID`), AVD% theo nguồn (`video
  VIDEO_ID`). Phễu Impressions → Nguồn → CTR → Retention có số thật; CTR dưới 500 impressions vẫn
  chưa đáng tin.
- **`yt-retention`**: `video VIDEO_ID --retention retention.csv` rồi
  `retention.py retention.csv --transcript joined.vi.srt`.
- **`yt-publish`**: đo lại ở ngày 3, 7, 28 bằng `video VIDEO_ID` (cột N1, N2... là view theo ngày).
  Mốc giờ 13 vẫn xem trong Studio.
- **`channel.md`**: sau mỗi lần đo, cập nhật bảng "Video đã đăng" (impressions, CTR, AVD%).

## Đọc số cho đúng

- So video với **video của chính kênh** cùng độ tuổi (ngày 7 với ngày 7), không so với kênh khác.
- AVD% phụ thuộc độ dài: video 30 phút có AVD% thấp hơn video 5 phút là bình thường.
- `relative_retention` trong CSV (0-1) so với video cùng độ dài trên YouTube: 0,5 là trung bình.
- Tiến độ YPP trong `ypp` là ước tính từ API; số chính thức ở Studio > Kiếm tiền. Từ 1/2/2027 kênh
  đăng ký mới cần 1.000 sub + 8.000 giờ xem/365 ngày hoặc 20 triệu view Shorts/90 ngày (hiện tại:
  4.000 giờ hoặc 10 triệu). Kênh đã trong YPP không bị ảnh hưởng.

## The gate

Chỉ đọc số liệu, không sửa kênh. Kết thúc bằng con số chính và câu hỏi: **chẩn đoán tiếp
(yt-diagnose) hay ghi vào channel.md?**
