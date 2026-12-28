# YouTube Channel Agent Skills

Bộ **38 Agent Skills** hỗ trợ xây dựng, tối ưu, cắt dựng và chẩn đoán kênh YouTube (tương thích Antigravity / Claude Code / Cursor).

## Thành phần

### 1. Bộ 5 Skills tổng hợp từ NotebookLM (*Học xây kênh youtube*)
- `yt-market` — Chọn thị trường (Vùng biển) & tuyến nội dung (Đàn cá) bằng dữ liệu định lượng.
- `yt-audience` — Khoanh tệp khán giả, đặt tên kênh bằng "từ sống", tối ưu độ giống tiêu đề (`>= 0.20`).
- `yt-hook60` — Tối ưu 60 giây đầu & 5 bản sửa hình ảnh dựa trên đường giữ chân thực tế.
- `yt-publish` — Toán giờ đăng (sweep delay 12–13h), vệ sinh số liệu 48h đầu, vòng đời 4 pha.
- `yt-diagnose` — Chẩn đoán phễu `Impressions → Traffic Source → CTR → Retention` & A/B testing.

### 2. Bộ 11 Skills từ `jakeschincariol/youtube-agent-skill`
`yt-audit`, `yt-chapters`, `yt-comment`, `yt-edit`, `yt-package`, `yt-plan`, `yt-retention`, `yt-script`, `yt-seo`, `yt-shorts`, `yt-viral` (kèm các tool Python 3 trong từng thư mục).

### 3. Skill bổ sung trong repo này
`yt-fetch` — Lấy transcript (`.srt`), danh sách video của kênh và tải video của chính bạn bằng `yt-dlp`, không cần API key. Thay cho `youtube-full` khi chỉ cần các file đầu vào cho các skill khác.
`yt-video` — Cắt/giữ đoạn theo timecode, ghép intro/outro, chuẩn âm lượng -14 LUFS, nhạc nền (ducking), phụ đề, chụp frame thumbnail bằng `ffmpeg`.
`yt-upload` — Đăng video qua YouTube Data API v3 (mặc định private, hẹn giờ, thumbnail, caption, playlist). Không có `--yes` thì chỉ in kế hoạch. Setup OAuth xem `SKILL.md`.
`yt-transcribe` — Tạo `.srt` có timecode từ file video trên máy bằng Whisper (mlx-whisper trên Mac M, tự cài qua `uv`), lọc câu Whisper bịa trên đoạn im lặng.
`yt-pipeline` — Thứ tự chạy các skill từ file quay thô tới video đã đăng (và Shorts), file truyền giữa các bước, 3 điểm dừng hỏi người dùng.

### 4. Skill từ `ZeroPointRepo/youtube-skills`
`youtube-full` — Lấy transcript, tìm kiếm video, duyệt kênh & playlist qua TranscriptAPI.

---

## Cài đặt trên máy khác

**Cách 1 — dùng luôn repo này làm project làm video:**
```bash
git clone https://github.com/PhuLD305/skii-youtube.git kenh-youtube
cd kenh-youtube
```

**Cách 2 — thêm vào một project đã có:**
```bash
git clone https://github.com/PhuLD305/skii-youtube.git /tmp/yt-skills
cd /duong/dan/project
mkdir -p .agents/skills .kiro/steering tests
cp -r /tmp/yt-skills/.agents/skills/* .agents/skills/
cp /tmp/yt-skills/AGENTS.md /tmp/yt-skills/CLAUDE.md .                 # luồng bắt buộc cho agent
cp /tmp/yt-skills/.kiro/steering/video-workflow.md .kiro/steering/     # Kiro tự nạp luồng
cp /tmp/yt-skills/tests/* tests/
cp -n /tmp/yt-skills/channel.md /tmp/yt-skills/voice.md .              # không ghi đè hồ sơ kênh đã có
grep -qx 'work/' .gitignore 2>/dev/null || echo 'work/' >> .gitignore  # file video không vào git
```

**Phần mềm cần có (macOS):**
```bash
brew install ffmpeg uv          # uv tự cài yt-dlp, Whisper, matplotlib, Pillow... khi tool cần
python3 tests/route_check.py    # kiểm tra: 54/54 câu mẫu chọn đúng skill
python3 tests/facts_check.py    # kiểm tra: thông tin dễ thay đổi còn hạn
```

**Sau khi cài:**
- Điền `channel.md` và `voice.md` (mọi skill viết nội dung đọc hai file này trước).
- Đăng video / lấy số liệu: làm một lần phần Setup OAuth trong `.agents/skills/yt-upload/SKILL.md`.
- Bắt đầu một video: nói với agent "làm video về ...". Agent chạy theo `AGENTS.md`; kiểm duyệt bằng
  `yt-studio` (`studio.py board <slug>` để xem đang ở bước nào).

Không có trong git (tự tạo khi dùng, nằm trong `work/`, `~/.config/yt-upload/`, `~/.cache/yt-skills/`):
file video, token đăng nhập Google, dữ liệu bản đồ và font tải về.

Có trong git để dùng chung giữa các máy (tự tạo ở gốc repo khi dùng): `lessons.md` (bài học của các vai),
`learned-sensors.json` (cảm biến học được), `ideas.json` (sổ ý tưởng của `yt-trends`). Repo public thì ai
cũng đọc được các file này, kể cả ý tưởng chưa làm. Commit và push sau khi thêm bài học hoặc ý tưởng, và
`git pull` trước khi làm trên máy khác để tránh xung đột.

### 5. Skill chủ đề chuyên sâu (video dựa trên dữ kiện)
`yt-research` — Nền chung: phân hạng nguồn A/B/C, sổ claims (`claims.py`: mọi số, năm, xếp hạng, trích dẫn phải có nguồn trước khi quay), biểu đồ video có ghi nguồn (`chart.py`, PNG hoặc MP4 động), bản quyền tư liệu, khai báo ảnh AI.
`yt-history` — Video lịch sử: cấu trúc nhân quả, chính sử/dã sử/truyền thuyết, âm-dương lịch, Can Chi, TCN, niên hiệu, tránh sai niên đại, chủ đề nhạy cảm. Tool `timeline.py`.
`yt-economics` — Video kinh tế: số liệu World Bank (`econ.py`), quy đổi lạm phát và tỷ giá đúng năm, PPP, CAGR, lỗi thường gặp, giới hạn khi nói về đầu tư.
`yt-geography` — Video địa lý và mọi bản đồ: `geo.py` vẽ bản đồ theo góc nhìn Việt Nam (tự ghi Hoàng Sa, Trường Sa, Biển Đông; inset khi cần), khoảng cách, diện tích, phép chiếu, giấy phép dữ liệu bản đồ.
`yt-science` — Video khoa học, công nghệ: `sci.py` kiểm bài gốc (DOI/arXiv/PubMed, bị rút, preprint, loại nghiên cứu), mức chắc chắn, rủi ro tương đối/tuyệt đối, thang đo, review công nghệ, chính sách y tế của YouTube.

### 6. Phong cách hình ảnh
`yt-style` — 300 phong cách hình ảnh/video từ thư viện TungDV AutoFlow & AutoMuse (dùng với sự cho phép của chủ sở hữu). `styles.py` gợi ý phong cách theo chủ đề và ghép prompt chuẩn cho Google Flow (Imagen/Veo) hoặc tool cá nhân từ danh sách cảnh, giữ nhân vật nhất quán. `styles.py sync` cập nhật thư viện.

### 7. Phân tích kênh khác
`yt-competitor` — Phân tích kênh đối thủ: trung vị view, nhịp đăng, thời lượng, xu hướng, series, chủ đề ăn view/yếu, kiểu tiêu đề; so sánh với kênh của bạn để tìm khoảng trống; và cách họ viết kịch bản (30 giây đầu, tốc độ nói, bước ngoặt, kêu gọi đăng ký, xưng hô) từ transcript top video so với video yếu.

### 8. Số liệu, đa ngôn ngữ, chính sách
`yt-analytics` — Số liệu kênh qua YouTube Analytics API (view, giờ xem, AVD%, sub, nguồn traffic, retention cho `yt-retention`, tiến độ YPP) và Reporting API (impressions, CTR theo nguồn).
`yt-localize` — Dịch phụ đề giữ timecode, dịch tiêu đề/mô tả giữ chương và link, kiểm tốc độ đọc, gắn vào `meta.json` để `yt-upload` gửi cùng video; kiểm track lồng tiếng.
`yt-policy` — Kiểm tra trước khi đăng: khai báo AI, quảng cáo trả phí, nội dung trẻ em, bản quyền nhạc/hình, phù hợp quảng cáo, y tế/tài chính, quy định Việt Nam (Biển Đông, TPCN, tư vấn đầu tư), điều kiện YPP. BLOCK thì không đăng.
`yt-upload` giờ gửi thêm khai báo AI (`ai_content`), quảng cáo trả phí, tiêu đề/mô tả đa ngôn ngữ và phụ đề nhiều ngôn ngữ.

### 9. Dựng video từ ảnh AI
`yt-voice` — Kiểm và làm sạch file thu âm (lọc ồn theo nền đo được, cổng tiếng ồn, nén, -16 LUFS); chuẩn bị kịch bản cho TTS tiếng Việt (số, ngày, đơn vị, viết tắt thành chữ).
`yt-assemble` — Dựng video từ giọng đọc và cảnh (ảnh AI, clip Veo, biểu đồ, bản đồ): cắt cảnh ở chỗ ngừng câu, zoom/lướt trên ảnh, nhạc nền tự nhỏ khi có lời, -14 LUFS, bản ngang và dọc, có cache để chỉ dựng lại cảnh đã sửa.
`yt-thumbnail` — Dựng thumbnail 16:9 chữ tiếng Việt (Be Vietnam Pro), bản A/B/C cho Test & Compare, xem thử ở cỡ điện thoại/cột đề xuất và lẫn giữa thumbnail đối thủ.

### 10. Chọn đề tài và kiểm kịch bản
`yt-trends` — Bắt xu hướng tự động: Google Trends VN, 7 bảng tin RSS, video vượt trội của đối thủ; chấm điểm theo nhu cầu thật (câu hỏi người xem gõ, view tuần này), khoảng trống, độ hợp kênh, rủi ro; viết brief có cổng bắt buộc "góc nhìn riêng"; sổ ý tưởng `ideas.json`; chạy hằng ngày được (launchd).
`yt-story` — Kiểm kịch bản trước khi quay: chào hỏi thừa, lời hứa của tiêu đề, nhịp hình ảnh, bước ngoặt, vòng lặp mở, câu dài, tường con số; so với video top của đối thủ.

### 11. Kiểm duyệt
`yt-studio` — Vòng đời video kiểu AI-DLC (đối chiếu aidlc-workflows v2.12.0): 7 giai đoạn, mỗi giai đoạn một vai làm và các vai khác duyệt độc lập qua packet giao cho sub-agent (đạo diễn, biên kịch, giọng nói, hình ảnh, bản quyền, câu chữ, dựng phim); cảm biến chặn/advisory có timeout, cảm biến `trace` kiểm các file còn khớp nhau; vòng duyệt adversarial tối đa 3 lượt rồi chuyển lên người; 3 phạm vi `nhanh` / `chuan` / `tai-lieu`; quay lại có giới hạn với re-verify; `STATUS.md` tự sinh; nghi thức rút bài học thành luật hoặc cảm biến (`lessons.md`, `learned-sensors.json`); nhật ký kiểm toán.

## Bảo trì
- `.agents/skills/_lib/ytskills.py` — code dùng chung (tải web khi Python thiếu chứng chỉ SSL, tự cài thư viện qua `uv`, tìm yt-dlp, ffprobe).
- `python3 tests/route_check.py` — kiểm tra mô tả skill: 45 câu yêu cầu mẫu có trỏ đúng skill không (đo bằng từ ngữ, là điều kiện cần chứ chưa đủ). `--overlap` liệt kê các cặp skill mô tả giống nhau.
- `python3 tests/facts_check.py` — các thông tin dễ thay đổi (điều kiện YPP, quota API, chính sách AI, quy định Việt Nam...) trong `_lib/facts.json`: mục nào quá hạn kiểm lại, chưa có nguồn, hoặc chữ trong skill đã bị sửa. Kiểm lại xong: `--verified <id>`.
