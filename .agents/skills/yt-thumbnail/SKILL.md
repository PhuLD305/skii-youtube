---
name: yt-thumbnail
description: >-
  Dựng và kiểm ảnh thumbnail 16:9: chữ tiếng Việt có viền, tô từ khóa, nhiều bản cho Test &
  Compare, xem ở cỡ điện thoại và cột đề xuất, đặt cạnh thumbnail đối thủ, giới hạn kích thước. Dùng cho
  "làm thumbnail", "thumbnail có dễ nhìn không", "3 bản thumbnail để test". Nghĩ chữ trên thumbnail:
  yt-package. / Make and check thumbnail images.
---
# yt-thumbnail

```bash
python3 thumb.py make bg.jpg --text "VÌ SAO THUA?" --highlight "THUA" -o work/x/thumb.jpg
python3 thumb.py make bg.jpg --text "A" --text "B" --text "C" -o work/x/thumb.jpg   # thumb.a/b/c.jpg
python3 thumb.py check work/x/thumb.jpg --title "Tiêu đề video"
python3 thumb.py check work/x/thumb.jpg --vs work/research/comp.json --title "..."  # cạnh đối thủ
```

## Quy trình

1. **Ý tưởng trước** (`yt-package`): thumbnail và tiêu đề là một cặp; chữ trên thumbnail nói điều
   tiêu đề chưa nói, tối đa 3-4 từ.
2. **Ảnh nền**: một chủ thể rõ, nền đơn giản, có khoảng trống cho chữ. Nguồn: frame của video
   (`yt-video frame --size 1920x1080`), ảnh AI (`yt-style`, nhớ khai báo AI nếu trông như thật), ảnh có giấy phép.
3. **`make`**: chữ nằm bên `--side` (mặc định trái), phần ảnh bên đó được làm tối (`--darken`), ảnh tự
   cắt lệch sang bên kia để chủ thể không bị chữ che. Màu từ khóa: `--highlight`.
4. **`check`**: mở file `.preview.png`. Nhìn 1 giây ở ô nhỏ nhất (168px): có đọc được chữ và nhận ra
   chủ thể không? Với `--vs`, thumbnail của bạn có viền vàng nằm lẫn giữa thumbnail đối thủ, như khi
   người xem lướt: nó có nổi bật không?
5. **Test & Compare** trong Studio: tối đa 3 bản; chỉ đổi một thứ giữa các bản (chữ, hoặc màu, hoặc
   ảnh), để biết cái gì tạo khác biệt. Cần đủ impressions mới có kết quả (`yt-analytics reach`).

## Tool kiểm gì

- Kỹ thuật: 16:9 (Shorts 9:16), rộng ≥ 640px (YouTube khuyên 3840x2160; mặc định tool ra 1920x1080, `--size 3840x2160` nếu muốn), ≤ 50 MB, JPEG/PNG (kiểm 12/2026).
- Chữ (khi ảnh do `make` tạo): số từ, chiều cao chữ ở cỡ 168px (dưới 11px là không đọc được), độ
  tương phản chữ và nền, chữ có lặp lại tiêu đề không.
- Ảnh: quá tối, quá rối (nhiều chi tiết nhỏ), màu chủ đạo trùng với thumbnail đối thủ.

## Không làm

- Chữ hoặc hình gây hiểu nhầm (hứa điều video không có), hình máu me, khiêu dâm: vi phạm chính sách và
  bị giới hạn quảng cáo (`yt-policy`).
- Logo, nhân vật có bản quyền, mặt người thật không đồng ý.
- Bản đồ trên thumbnail: tạo bằng `geo.py`, không dùng ảnh mạng (chủ quyền, `yt-geography`).

Font Be Vietnam Pro (SIL Open Font License) được tải một lần về `~/.cache/yt-skills/fonts`; không
có mạng thì dùng Arial Bold của máy.

## The gate

Chỉ tạo ảnh. Gửi thumbnail lên là việc của `yt-upload` (`thumbnail VIDEO_ID thumb.jpg --yes`). Kết
thúc bằng đường dẫn ảnh, preview và câu hỏi: **dùng bản nào, hay sửa?**
