# YouTube Channel Agent Skills

Bộ **22 Agent Skills** hỗ trợ xây dựng, tối ưu, cắt dựng và chẩn đoán kênh YouTube (tương thích Antigravity / Claude Code / Cursor).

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

```bash
git clone <REPO_URL> youtube-skills
mkdir -p .agents/skills
cp -r youtube-skills/.agents/skills/* .agents/skills/
```

*(Tùy chọn: copy `voice.md` vào project hoặc `~/.claude/youtube/voice.md` để tùy chỉnh giọng điệu kênh).*
