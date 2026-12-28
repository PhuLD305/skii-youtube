---
name: yt-pipeline
description: >-
  Thứ tự chạy các skill cho cả một video, từ ý tưởng hoặc file quay thô tới đã đăng (và Shorts), file
  truyền giữa các bước, 3 chỗ dừng hỏi người dùng. Dùng cho "làm video này từ đầu đến cuối", "dựng rồi
  đăng giúp", hoặc yêu cầu chạm từ 3 skill trở lên. / End-to-end orchestration.
---
# yt-pipeline

Skill điều phối. Nó không có tool riêng; mỗi bước gọi tool của skill khác. Đọc `SKILL.md` của skill
con **khi tới bước đó**, không nạp hết từ đầu. Đường dẫn tool tính từ `.agents/skills/`.

## Chọn đề tài (bước 1.2 của AGENTS.md, khi chưa có ý tưởng)

Luật thứ tự và các cổng nằm ở `AGENTS.md` ở gốc repo; file này chỉ là bảng lệnh chi tiết.

| # | Việc | Lệnh | Ra |
|---|---|---|---|
| 1.2a | Quét xu hướng và chấm điểm | `yt-trends/trends.py run` (thêm `--comp` nếu đã có `comp.json` của đối thủ) | `work/trends/NGÀY.md` |
| 1.2b | Đưa người dùng top 5-8 chủ đề kèm "vì sao bây giờ" và rủi ro; người dùng chọn một hoặc bỏ hết | | |
| 1.2c | Brief | `trends.py brief ... N --slug <slug>` | `work/<slug>/brief.md` |
| 1.2d | Góc nhìn riêng | agent đề xuất 2-3 góc, **người dùng chọn và duyệt**, rồi điền brief; `trends.py brief-check` phải qua | |
| 2.2b | Sau khi có kịch bản | `yt-story/story.py check script.md --title "..."` (hết FAIL) | |

1.2b và 1.2d là việc cần người quyết định nên **không thể bỏ qua**: đây không phải một chỗ dừng thứ tư
mà là điều kiện của bước 1.2 (không có đề tài/góc do người dùng chọn thì chưa có gì để làm tiếp). Nếu
người dùng đã đưa sẵn đề tài và góc nhìn thì bỏ qua cả bước này và ghi thẳng vào `brief.md`.
Agent không tự chọn chủ đề và không tự viết "Góc nhìn riêng" rồi coi như xong. Lý do: chính sách
"inauthentic content" của YouTube (video làm hàng loạt từ trend, không có góc riêng, không được kiếm
tiền). Mỗi tuần khoảng 1 video theo trend, còn lại là chủ đề bền (`yt-plan`). Sau khi đăng ghi kết quả:
`trends.py log "chủ đề" --status published --video-id ID`.

## Trước khi quay

Video dựa trên dữ kiện (lịch sử, kinh tế, địa lý, khoa học kỹ thuật): đọc `yt-research` và skill chủ
đề (`yt-history`, `yt-economics`, `yt-geography`, `yt-science`) trước `yt-script`. Kịch bản, sổ
claims, biểu đồ, bản đồ nằm trong `work/<slug>/` cùng file quay; `claims.py check` phải qua trước
khi quay.

Video dựng bằng hình AI: `yt-style` chọn phong cách và viết prompt cho từng cảnh từ kịch bản
(`work/<slug>/prompts.txt`); bản đồ và biểu đồ vẫn làm bằng `geo.py` / `chart.py`, không tạo bằng AI.

## Thư mục làm việc

Mỗi video một thư mục `work/<slug>/` ở gốc project (đã nằm trong `.gitignore`). Mọi file của video
đó nằm ở đây, nên tiếp tục giữa chừng chỉ cần `ls work/<slug>/`: file nào đã có thì bước đó xong,
bỏ qua. Các tool không ghi đè file cũ, nên chạy lại an toàn.

```
work/<slug>/
  raw.mp4               file quay gốc (copy hoặc symlink, không sửa)
  raw.vi.srt            transcript để tìm chỗ cắt
  cuts.json             danh sách cắt đã được duyệt
  raw.cut.mp4           bản đã cắt
  joined.mp4            + intro/outro
  joined.vi.srt         transcript cuối: caption + chapters
  final.mp4             + nhạc + chuẩn âm lượng = bản để đăng
  thumb-*.jpg, meta.json
```

## Các bước

| # | Việc | Lệnh / skill | Ra |
|---|---|---|---|
| 1 | Kiểm tra file | `yt-video/video.py info raw.mp4` | thời lượng, có audio |
| 2 | Transcript nháp | `yt-transcribe/transcribe.py raw.mp4 --model small` | `raw.vi.srt` |
| 3 | Tìm chỗ cắt | `yt-edit/deadair.py raw.vi.srt --json > cuts.json` | `cuts.json` |
| ⏸ | **Dừng 1** | đưa tóm tắt cắt (số giây bỏ, các REPEAT) + đoạn người dùng muốn bỏ thêm | |
| 4 | Cắt | `yt-edit/apply_edl.py raw.mp4 cuts.json`, thêm `yt-video trim --cut` nếu có | `raw.cut.mp4` |
| 5 | Ghép | `yt-video concat intro.mp4 raw.cut.mp4 outro.mp4 -o joined.mp4` (không có intro thì bỏ, đổi tên) | `joined.mp4` |
| 6 | Transcript cuối | `yt-transcribe/transcribe.py joined.mp4 --prompt "..."` | `joined.vi.srt` |
| 7 | Nhạc, âm lượng | `yt-video music` (nếu có nhạc) → `yt-video loudnorm -o final.mp4` | `final.mp4` |
| 8 | Chapters | `yt-chapters/chapters.py joined.vi.srt`, viết lại tiêu đề từng chương | khối chapters |
| 9 | Tiêu đề, thumbnail | `yt-package` (+ `yt-video frame --size 1280x720` lấy 3-5 ảnh) | |
| 10 | Mô tả, tag | `yt-seo`, chèn khối chapters vào mô tả | |
| 11 | Giờ đăng | `yt-publish` + `channel.md` | `publish_at` |
| ⏸ | **Dừng 2** | tiêu đề + thumbnail + mô tả + giờ đăng, một lần | `meta.json` |
| 11b | Dịch (tùy chọn) | `yt-localize`: phụ đề + tiêu đề/mô tả tiếng Anh vào `meta.json` | `joined.en.srt` |
| 11c | Kiểm tra chính sách | `yt-policy/policy.py check work/<slug>`; còn BLOCK thì dừng, sửa | |
| 12 | Kế hoạch đăng | `yt-upload/upload.py upload final.mp4 --meta meta.json` (không `--yes`) | |
| ⏸ | **Dừng 3** | đưa nguyên kế hoạch, chờ "đăng" rõ ràng | |
| 13 | Đăng | như bước 12 + `--yes`, `captions` = `joined.vi.srt` | link Studio |
| 14 | Ghi sổ | thêm dòng vào "Video đã đăng" trong `channel.md`; giờ 13 xem trong Studio; ngày 3/7/28 đo bằng `yt-analytics video VIDEO_ID` rồi `yt-diagnose` | |

Vì sao thứ tự này:
- Bước 6 transcribe `joined.mp4`, không phải `raw`: sau khi cắt và ghép, mọi timecode cũ đều sai.
  Làm trước bước 7 vì nhạc nền làm Whisper nghe kém; nhạc và loudnorm không đổi thời lượng nên
  `joined.vi.srt` vẫn khớp `final.mp4`.
- `loudnorm` luôn là bước âm thanh cuối, sau nhạc.
- Bước 2 dùng `small` cho nhanh (chỉ cần biết chỗ lặng), bước 6 dùng `turbo` (thành caption công khai).

## Video dựng từ ảnh AI và giọng đọc (không có file quay)

| # | Việc | Skill | Ra |
|---|---|---|---|
| A1 | Kịch bản có `[ON SCREEN]` | `yt-script` (+ `yt-research`, skill chủ đề); kiểm `yt-story check` | `script.md` |
| A2 | Kịch bản cho giọng AI | `yt-voice prep script.md` | `script.tts.txt` |
| A3 | Thu âm hoặc tạo giọng TTS, làm sạch | `yt-voice analyze` → `clean` | `voice.clean.wav` |
| A4 | Timecode lời đọc | `yt-transcribe voice.clean.wav --prompt "..."` | `voice.clean.vi.srt` |
| A5 | Prompt từng cảnh, tạo hình | `yt-style scenes` → Google Flow / tool cá nhân | `images/01.png`... |
| A6 | Biểu đồ, bản đồ | `chart.py`, `geo.py` → `images/NN_chart.png`, `NN_map.png` | |
| ⏸ | **Dừng 1** | duyệt phong cách + vài ảnh mẫu trước khi tạo cả bộ | |
| A7 | Dựng | `yt-assemble plan` → `check` → `render --fast` (nháp) → `render` | `final.mp4` |
| A8 | Thumbnail | `yt-package` (chữ) → `yt-thumbnail make` → `check --vs` | `thumb.jpg` |
| | tiếp tục như bước 8-14 ở trên (chapters, SEO, giờ đăng, dịch, `yt-policy`, upload) | | |

## Shorts từ cùng video

Sau bước 4, đọc `yt-shorts/SKILL.md`, chọn đoạn từ `raw.vi.srt` (timecode của `raw.mp4`), cắt bằng
`make_shorts.py raw.mp4 --spans ... --srt raw.vi.srt --out work/<slug>/shorts`. Mỗi Short đăng
riêng bằng `yt-upload` (video dọc ≤ 3 phút YouTube tự coi là Short), mỗi cái vẫn qua Dừng 3.

## Ba lần dừng, không hơn

Ngoài ba chỗ ⏸, cứ làm tiếp, không hỏi xác nhận từng bước. Chỉ dừng thêm khi:
- một tool báo lỗi mà sửa tham số không hết,
- kết quả lệch hẳn kỳ vọng (cắt quá 40% thời lượng, transcript gần như rỗng, video ra có độ dài lạ).

Người dùng nói "không cần hỏi" thì bỏ Dừng 1 và 2, **không bao giờ bỏ Dừng 3**.

## Giữ token thấp

- Đừng in cả transcript; tool đã tóm tắt. Chỉ đọc .srt khi chọn Shorts hoặc viết chapters, và đọc
  một lần.
- Lệnh dài (transcribe, encode video > 10 phút) chạy nền, ghi log ra file, đọc dòng cuối.
- Bản nháp dùng `--fast` của `yt-video`; bản cuối `final.mp4` encode thường.

## The gate

Skill này chỉ sắp xếp thứ tự. Mọi giới hạn của skill con vẫn giữ nguyên, nhất là: chỉ `yt-upload`
được đăng, và chỉ sau Dừng 3.
