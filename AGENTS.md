# AGENTS.md — Luồng bắt buộc khi làm một video mới

File này là luật cho mọi agent (Kiro, Claude Code, Cursor, Antigravity, Codex...) làm việc trong
repo. Khi người dùng yêu cầu **làm / tạo / dựng / đăng một video mới** (dài hoặc Shorts), agent
**phải** chạy đúng luồng dưới đây, theo đúng thứ tự, không nhảy bước, không tự ý bỏ cổng.

Chi tiết từng lệnh nằm trong `SKILL.md` của skill tương ứng (`.agents/skills/<skill>/SKILL.md`).
Chỉ đọc `SKILL.md` của một skill **khi tới bước đó**. Bảng lệnh gốc: `yt-pipeline/SKILL.md`.

---

## 0. Khởi động (luôn làm trước tiên)

1. Đọc `channel.md` và `voice.md` ở gốc repo. Ô nào trống thì để trống, không đoán.
2. Đặt `slug` (chữ thường, không dấu, nối bằng `-`), tạo `work/<slug>/`.
   Đã có thư mục đó thì đây là **tiếp tục**: `ls work/<slug>/` và `cat work/<slug>/STATUS.md`,
   bước nào đã có file ra thì bỏ qua.
3. Xác định **loại video** (hỏi nếu chưa rõ, đây là câu hỏi duy nhất được hỏi ở bước 0):
   - **Loại Q**: có file quay thật (`raw.mp4`).
   - **Loại A**: dựng từ ảnh/clip AI + giọng đọc (không có file quay).
   - **Loại S**: Shorts cắt từ một video dài đã có.
4. Xác định **video có dựa trên dữ kiện không** (lịch sử, kinh tế, địa lý, khoa học, công nghệ,
   sức khỏe, số liệu). Có thì bắt buộc đi qua `yt-research` + skill chủ đề ở Pha 2.
5. Chạy `python3 .agents/skills/yt-studio/studio.py init <slug> --type <A|Q|S> [--factual] --title "..."`
   (phạm vi mặc định `chuan`; `--scope nhanh` khi người dùng nói "không cần hỏi", `--scope tai-lieu` cho
   video đầu tư / nhạy cảm). Mỗi pha: `studio.py task` (việc của vai làm) → làm → `studio.py sense` →
   với mỗi vai duyệt `studio.py review <slug> <stage> <vai>` rồi **giao file packet cho một sub-agent
   riêng** làm người duyệt (người làm không tự duyệt) → `studio.py gate`. Cổng đóng thì sửa rồi duyệt lại;
   không sang pha sau khi cổng chưa mở. Sửa file của pha đã duyệt: `studio.py loopback`.
   Ba chỗ dừng ⏸ và cổng chọn đề tài là các cổng "người" của studio: `approve --by "<tên người>"` chỉ sau
   khi người dùng đồng ý; Dừng 3 cần `--word "đăng"`. Chi tiết: `yt-studio/SKILL.md`.
6. `work/<slug>/STATUS.md` (cùng các bước với mẫu ở cuối file này) do `studio.py` **tự sinh** sau
   mỗi lệnh; đừng sửa tay.
   Đây là cách duy nhất để biết video đang ở đâu (`studio.py board <slug>` cho bảng duyệt).
---

## Pha 1. Định vị và ý tưởng

| # | Việc | Skill | Ra | Khi nào |
|---|---|---|---|---|
| 1.1 | Chọn ngách, tệp khán giả | `yt-market`, `yt-audience` | cập nhật `channel.md` | chỉ khi `channel.md` còn trống phần ngách / khán giả |
| 1.2 | Tìm đề tài, xem cái gì đang chạy trong ngách | `yt-trends` (`trends.py run` → `brief --slug <slug>` → `brief-check`), `yt-viral` / `yt-competitor` | `work/<slug>/brief.md`, `research.md` | khi chưa có ý tưởng hoặc người dùng muốn so đối thủ |
| 1.3 | Tiêu đề + chữ thumbnail **nháp** | `yt-package` | `work/<slug>/package.md` | luôn làm, trước kịch bản: video phải hứa được điều gì thì kịch bản mới giữ đúng lời hứa |

---

## Pha 2. Nghiên cứu và kịch bản

| # | Việc | Skill | Ra |
|---|---|---|---|
| 2.1 | Nguồn, dữ kiện (video dựa trên dữ kiện) | `yt-research` + `yt-history` / `yt-economics` / `yt-geography` / `yt-science` | ghi chú nguồn |
| 2.2 | 5 hook có chấm điểm → kịch bản đầy đủ có `[ON SCREEN]` | `yt-script` (`hookscore.py`), nguyên tắc 60 giây đầu của `yt-hook60` | `script.md` |
| 2.2b | Kiểm kịch bản giữ chân (mở đầu, 15 giây đầu, câu dài, CTA sớm), sửa rồi chạy lại | `yt-story/story.py check script.md --title "..."` | |
| 2.3 | Sổ claims | `yt-research/claims.py extract script.md` → điền nguồn | `script.claims.json` |
| 🔒 | **Cổng claims** | `claims.py check script.md` **phải exit 0** trước khi quay / tạo giọng | |
| 2.4 | Biểu đồ, bản đồ | `yt-research/chart.py`, `yt-geography/geo.py` (**không** vẽ bản đồ/biểu đồ bằng AI) | `images/NN_chart.png`, `NN_map.png` |

Loại Q quay theo `script.md` rồi đặt file vào `work/<slug>/raw.mp4` (copy/symlink, không sửa gốc).

---

## Pha 3. Sản xuất

### Loại Q — có file quay

| # | Việc | Lệnh | Ra |
|---|---|---|---|
| Q1 | Kiểm tra file | `yt-video/video.py info raw.mp4` | |
| Q2 | Transcript nháp | `yt-transcribe/transcribe.py raw.mp4 --model small` | `raw.vi.srt` |
| Q3 | Tìm chỗ cắt | `yt-edit/deadair.py raw.vi.srt --json > cuts.json` | `cuts.json` |
| ⏸ | **Dừng 1**: tóm tắt số giây bỏ, các REPEAT, hỏi đoạn muốn bỏ thêm | | |
| Q4 | Cắt | `yt-edit/apply_edl.py raw.mp4 cuts.json` | `raw.cut.mp4` |
| Q5 | Ghép intro/outro | `yt-video concat ...` | `joined.mp4` |
| Q6 | Transcript cuối (model `turbo`) | `yt-transcribe/transcribe.py joined.mp4 --prompt "..."` | `joined.vi.srt` |
| Q7 | Nhạc → chuẩn âm lượng (luôn cuối) | `yt-video music` → `yt-video loudnorm -o final.mp4` | `final.mp4` |

### Loại A — ảnh AI + giọng đọc

| # | Việc | Lệnh | Ra |
|---|---|---|---|
| A1 | Kịch bản cho TTS | `yt-voice/voice.py prep script.md` | `script.tts.txt` |
| A2 | Thu âm / tạo giọng → kiểm → làm sạch | `voice.py analyze` → `voice.py clean` | `voice.clean.wav` |
| A3 | Timecode lời đọc | `yt-transcribe voice.clean.wav --prompt "..."` | `voice.clean.vi.srt` |
| A4 | Chọn phong cách, prompt từng cảnh | `yt-style/styles.py suggest` → `styles.py scenes` | `prompts.txt` |
| ⏸ | **Dừng 1**: duyệt phong cách + vài ảnh mẫu trước khi tạo cả bộ | | |
| A5 | Tạo hình (Google Flow / tool cá nhân) | | `images/01.png`... |
| A6 | Dựng | `yt-assemble/assemble.py plan` → `check` → `render --fast` (nháp) → `render` | `final.mp4` |

Ở loại A, `voice.clean.vi.srt` đóng vai `joined.vi.srt` cho các bước sau.

### Loại S — Shorts

Đọc `yt-shorts/SKILL.md`, chọn đoạn từ `raw.vi.srt`, cắt bằng `make_shorts.py ... --out
work/<slug>/shorts`. Short mới từ ảnh/giọng: `assemble.py render ... --size 1080x1920`.
Mỗi Short đi tiếp Pha 4–5 riêng và qua Dừng 3 riêng.

---

## Pha 4. Đóng gói

| # | Việc | Skill | Ra |
|---|---|---|---|
| 4.1 | Chapters (viết lại tiêu đề từng chương) | `yt-chapters/chapters.py joined.vi.srt` | khối chapters |
| 4.2 | Chốt tiêu đề + chữ thumbnail | `yt-package/title.py` (từ bản nháp 1.3) | |
| 4.3 | Ảnh thumbnail A/B/C, kiểm cỡ điện thoại, cạnh đối thủ | `yt-thumbnail/thumb.py make` → `check --vs` | `thumb.*.jpg` |
| 4.4 | Mô tả, tag, chèn chapters + khối Nguồn (`claims.py sources`) | `yt-seo` | |
| 4.5 | Giờ đăng | `yt-publish` + `channel.md` | `publish_at` |
| ⏸ | **Dừng 2**: đưa tiêu đề + thumbnail + mô tả + giờ đăng một lần | | `meta.json` |

---

## Pha 5. Kiểm tra và đăng

| # | Việc | Skill | Ra |
|---|---|---|---|
| 5.1 | Dịch (tùy chọn) | `yt-localize` | `joined.en.srt`, `meta.json` |
| 🔒 | **Cổng chính sách**: `yt-policy/policy.py check work/<slug>`. Còn **BLOCK** thì dừng, sửa, chạy lại | `yt-policy` | |
| 5.2 | Kế hoạch đăng (không `--yes`) | `yt-upload/upload.py upload final.mp4 --meta meta.json` | |
| ⏸ | **Dừng 3**: đưa nguyên kế hoạch, chờ người dùng nói rõ **"đăng"** | | |
| 5.3 | Đăng | như 5.2 + `--yes`; caption = `joined.vi.srt` | link Studio |

---

## Pha 6. Sau khi đăng

| # | Việc | Skill |
|---|---|---|
| 6.1 | Thêm dòng vào "Video đã đăng" trong `channel.md` | |
| 6.2 | Giờ 13: impressions trong Studio | `yt-publish` |
| 6.3 | Ngày 3 / 7 / 28: đo và chẩn đoán | `yt-analytics video VIDEO_ID` → `yt-diagnose` → `yt-retention` / `yt-hook60` nếu retention yếu |
| 6.4 | Trả lời bình luận | `yt-comment` |
| 6.5 | Ghi kết quả vào sổ ý tưởng (nếu đề tài đến từ `yt-trends`) | `trends.py log "..." --status published --video-id ID` |

---

## Luật cứng (không ngoại lệ)

1. **Thứ tự pha 0 → 6 là cố định.** Không viết mô tả trước khi có `final.mp4`, không dựng trước
   khi qua cổng claims (nếu video dựa trên dữ kiện).
2. **Hai cổng 🔒 không được bỏ:** `claims.py check` phải qua trước khi quay/tạo giọng;
   `policy.py check` không còn BLOCK trước khi upload.
3. **Ba chỗ dừng ⏸, không hơn.** Ngoài đó cứ làm tiếp, không hỏi từng bước. Chỉ dừng thêm khi tool
   lỗi mà sửa tham số không hết, hoặc kết quả lệch hẳn (cắt > 40% thời lượng, transcript gần rỗng,
   độ dài video lạ). Người dùng nói "không cần hỏi" thì bỏ Dừng 1 và 2, **không bao giờ bỏ Dừng 3**.
4. **Chỉ `yt-upload` được đăng, và chỉ sau Dừng 3** với lời "đăng" rõ ràng. Mặc định private.
5. **Bản đồ và biểu đồ** làm bằng `geo.py` / `chart.py`, không tạo bằng AI. Bản đồ Việt Nam phải có
   Hoàng Sa, Trường Sa, Biển Đông.
6. **Không ghi đè, không sửa file gốc.** Mọi file của video nằm trong `work/<slug>/` (đã gitignore).
7. **`STATUS.md` do `studio.py` sinh ra sau mỗi lệnh; `studio.py board <slug>` là trạng thái duyệt.** Bước không có file ra trong `work/<slug>/` coi như chưa làm.
8. **Giữ token thấp:** không in cả transcript; lệnh dài (transcribe, encode > 10 phút) chạy nền,
   ghi log ra file, đọc dòng cuối; bản nháp dùng `--fast`.
9. Mọi giới hạn riêng trong `SKILL.md` của từng skill vẫn giữ nguyên; file này chỉ quy định thứ tự.

---

## Mẫu `work/<slug>/STATUS.md`

```markdown
# <slug>
- Loại: Q | A | S        - Dựa trên dữ kiện: có | không      - Skill chủ đề:
- Tiêu đề nháp:

## Pha 1. Định vị
- [ ] 1.1 channel.md đủ ngách/khán giả (bỏ qua nếu đã có)
- [ ] 1.2 research.md (tùy chọn)
- [ ] 1.3 package.md (tiêu đề + chữ thumbnail nháp)
## Pha 2. Kịch bản
- [ ] 2.1 nguồn (nếu dựa trên dữ kiện)
- [ ] 2.2 script.md
- [ ] 2.2b story.py check đã xử lý
- [ ] 2.3 script.claims.json
- [ ] 🔒 claims.py check qua
- [ ] 2.4 biểu đồ / bản đồ (nếu cần)
## Pha 3. Sản xuất
- [ ] ... (các bước Q1–Q7 hoặc A1–A6 hoặc S)
- [ ] ⏸ Dừng 1 đã duyệt
- [ ] final.mp4
## Pha 4. Đóng gói
- [ ] 4.1 chapters  - [ ] 4.2 tiêu đề  - [ ] 4.3 thumbnail  - [ ] 4.4 mô tả/tag  - [ ] 4.5 giờ đăng
- [ ] ⏸ Dừng 2 đã duyệt → meta.json
## Pha 5. Đăng
- [ ] 5.1 dịch (tùy chọn)
- [ ] 🔒 policy.py check không BLOCK
- [ ] 5.2 kế hoạch đăng
- [ ] ⏸ Dừng 3: người dùng nói "đăng"
- [ ] 5.3 đã đăng — link:
## Pha 6. Sau đăng
- [ ] channel.md  - [ ] giờ 13  - [ ] ngày 3  - [ ] ngày 7  - [ ] ngày 28
```
