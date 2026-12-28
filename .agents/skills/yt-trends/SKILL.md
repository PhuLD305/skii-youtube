---
name: yt-trends
description: >-
  Tự động bắt xu hướng ở Việt Nam và chọn đề tài video: quét Google Trends, báo (VnExpress, Thanh
  Niên, Dân trí, Tuổi Trẻ), video vượt trội của đối thủ, rồi chấm điểm từng chủ đề theo nhu cầu thật
  (câu hỏi người xem gõ, view video tuần này), khoảng trống, độ hợp kênh và rủi ro; viết brief bắt
  buộc có góc nhìn riêng. Dùng cho "tuần này làm gì", "tuần này nên làm video về chủ đề gì", "xu hướng
  hôm nay", "đang hot gì", "chủ đề đang hot", "tìm đề tài", "bắt trend", "ý tưởng video". Chọn ngách
  cho kênh mới: yt-market. Lên lịch nhiều video: yt-plan. Tìm video viral cả ngách: yt-viral.
---
# yt-trends

```bash
python3 trends.py run                                   # quét + chấm điểm -> work/trends/NGÀY.md và .json
python3 trends.py run --comp work/research/comp.json    # thêm video vượt trội gần đây của đối thủ (yt-competitor)
python3 trends.py run --pillars "lịch sử,kinh tế" --notify
python3 trends.py show work/trends/2026-12-28.json --top 15
python3 trends.py brief work/trends/2026-12-28.json 3 --slug lam-phat    # -> work/lam-phat/brief.md
python3 trends.py brief-check work/lam-phat/brief.md    # CỔNG: góc nhìn riêng đã viết chưa
python3 trends.py log "Lạm phát" --status published --video-id ID --views-28d 41000
python3 trends.py ledger                                # sổ ý tưởng (ideas.json) và điểm có dự đoán đúng không
python3 trends.py sources                               # nguồn nào còn sống
```

Một lần `run` mất khoảng 20-90 giây, chỉ dùng nguồn công khai, không cần key.

## Nó làm gì

1. **Quét** ~450 tín hiệu: Google Trends hằng ngày (kèm lượt tìm), 7 bảng tin RSS, video vượt trội
   (≥ 2 lần trung vị, trong 30 ngày) của các kênh đối thủ nếu có `--comp`.
2. **Gom** các tín hiệu về cùng một tên riêng thành chủ đề. Một chủ đề có tín hiệu từ nhiều **loại**
   nguồn (tìm kiếm + báo + YouTube) đáng tin hơn một chủ đề chỉ xuất hiện ở một tờ báo.
3. **Làm giàu** 24 chủ đề đầu: gợi ý tìm kiếm YouTube (những câu hỏi thật người ta gõ), video YouTube
   tuần này đúng chủ đề (có ai làm chưa, view bao nhiêu), lượt xem Wikipedia 3 ngày qua so với mức thường.
4. **Chấm điểm** (xếp hạng gợi ý, không phải dự đoán), mỗi phần hiện riêng để bạn cãi lại:
   - momentum /30: số loại nguồn, lượt tìm, độ mới, Wikipedia tăng đột biến
   - nhu cầu /25: số câu hỏi người xem gõ, view video đúng chủ đề tuần này
   - khoảng trống /15: có nhu cầu nhưng ít video đúng chủ đề tuần này
   - hợp kênh /20: bao nhiêu tiêu đề thuộc lịch sử / kinh tế / địa lý / khoa học
   - có tài liệu nền /10: có bài Wikipedia khớp tên để bắt đầu nghiên cứu
5. **Loại hoặc cảnh báo rủi ro**: loại hẳn thể thao/giải trí, tin đồn, vụ án đang điều tra; cảnh báo
   chính trị/xung đột, tài chính, y tế, tin nóng (đợi 24-48 giờ cho số liệu ổn định).

## Cách dùng đúng

**Đừng chạy theo trend. Dùng trend làm cái cớ để giải thích điều bền.** Tin hôm nay cho người xem một
lý do để bấm; giá trị nằm ở phần nền mà báo không có thời gian giải thích:

| Tin | Video |
|---|---|
| Starship hạ cánh bằng cánh tay | Vì sao SpaceX nổ tên lửa nhiều lần mà vẫn tiếp tục (kinh tế của việc thử-sai) |
| Giá vàng phá đỉnh | Vàng đã từng giữ giá như thế nào qua các khủng hoảng, quy đổi theo lạm phát (`econ.py real`) |
| Căng thẳng ở một vùng biển | Bản đồ: ai kiểm soát gì, khoảng cách thật (`geo.py`), tiền lệ lịch sử |

- Tin dưới 24 giờ: số liệu còn đổi theo giờ, claim khó kiểm. Làm phần **bối cảnh** (lịch sử, địa lý,
  cách một con số được đo), không đưa tin lại.
- Trụ nội dung mặc định: lịch sử, kinh tế, địa lý, khoa học. Đổi bằng `--pillars` hoặc sửa theo `channel.md`.
- Chủ đề ngoài trụ nội dung chỉ làm khi tìm được góc nối vào trụ; nếu không, bỏ.
- Mỗi tuần: ~1 video theo trend + còn lại là chủ đề bền (`yt-plan`). Chỉ có trend thì kênh không có
  gì để người xem quay lại, và video cũ chết sau vài ngày.

## Brief và cổng "góc nhìn riêng"

`brief` ghi `work/<slug>/brief.md` gồm: vì sao bây giờ, câu hỏi người xem đang gõ, **3-5 video đã có
trên YouTube** (video của bạn phải khác), nguồn để bắt đầu, rủi ro, hạn làm. Các phần sau để trống và
`brief-check` **chặn viết kịch bản** cho tới khi điền:

- **Góc nhìn riêng**: điều video này nói mà các video trên chưa nói, và vì sao người xem cần nó
- **Câu hỏi chính** của video và phút nào trả lời
- **Nguồn A** sẽ dùng
- **Định dạng** (dài / Short)

Đây là chỗ giữ cho video là của bạn: danh sách trend ai cũng quét được, góc nhìn thì không. Video làm
hàng loạt từ trend mà không có góc riêng là thứ chính sách "inauthentic content" của YouTube nhắm tới
(mất khả năng kiếm tiền). Vì vậy tool tự động hóa **tìm và nghiên cứu**, không tự động hóa **chọn góc và đăng**.

## Chạy hằng ngày (tùy chọn)

Chạy tay mỗi sáng, hoặc lên lịch bằng launchd. Tạo `~/Library/LaunchAgents/com.yt.trends.plist`:

```xml
<?xml version="1.0" encoding="UTF-8"?>
<plist version="1.0"><dict>
  <key>Label</key><string>com.yt.trends</string>
  <key>ProgramArguments</key><array>
    <string>/usr/bin/python3</string>
    <string>/ĐƯỜNG/DẪN/project/.agents/skills/yt-trends/trends.py</string>
    <string>run</string><string>--quiet</string><string>--notify</string>
  </array>
  <key>StartCalendarInterval</key><dict><key>Hour</key><integer>7</integer><key>Minute</key><integer>30</integer></dict>
  <key>StandardErrorPath</key><string>/tmp/yt-trends.err</string>
</dict></plist>
```
Bật: `launchctl load ~/Library/LaunchAgents/com.yt.trends.plist`. 7:30 mỗi sáng nó ghi báo cáo vào
`work/trends/` và hiện thông báo top 3. Mình không tự cài lịch này; bạn tự bật.

## Học từ kết quả

Ghi mỗi ý tưởng đã làm: `trends.py log "chủ đề" --status published --video-id ID --views-28d N` (lấy view
bằng `yt-analytics`). Khi có từ 6 video, `ledger` in tương quan giữa điểm và log(view) của chính kênh bạn.
Gần 0 nghĩa là cách chấm điểm này chưa dự đoán được gì cho kênh bạn: sửa trọng số trong `score()`.

## Giới hạn

- Gom chủ đề theo tên riêng nên đôi khi gộp sai hoặc gán nhãn bằng một tên (ví dụ "NASA" cho cả câu chuyện
  Starship). Đọc phần "tín hiệu" của từng mục, đừng chỉ đọc nhãn.
- Phân loại trụ nội dung bằng từ khóa, có thể nhầm. Wikipedia chỉ khớp khi trùng đúng tên bài.
- Nguồn là tiếng Việt và tin quốc tế qua báo Việt; ngách nước ngoài cần thêm nguồn.
- Google Trends RSS chỉ cho khoảng 10 truy vấn trong ngày; YouTube không cho trang Thịnh hành qua API
  (từ 7/2025 `mostPopular` chỉ còn nhạc, phim, game).

## The gate

Chỉ đọc nguồn công khai và ghi file. Không đăng gì. Kết thúc bằng top chủ đề và câu hỏi: **chọn chủ đề
nào để viết brief, hay bỏ tất cả?**
