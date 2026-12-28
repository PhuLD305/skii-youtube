---
name: yt-studio
description: >-
  Quy trình làm video theo kiểu AI-DLC: 7 giai đoạn (ý đồ, kịch bản, thiết kế hình và tiếng, dựng,
  đóng gói, phát hành, vận hành), mỗi giai đoạn có cảm biến tự động đo file và 6 vai duyệt (đạo diễn,
  biên kịch, giám sát giọng nói, giám sát hình ảnh, giám sát bản quyền, biên tập câu chữ); cổng chỉ mở
  khi mọi vai PASS; nhật ký kiểm toán; bài học rút ra cho video sau. Dùng cho "kiểm duyệt video",
  "duyệt trước khi đăng", "quy trình có người duyệt", "video đang ở bước nào", "board". Thứ tự lệnh
  chi tiết: yt-pipeline.
---
# yt-studio
Lớp kiểm duyệt nằm trên luồng `AGENTS.md`. `AGENTS.md` nói **làm gì, theo thứ tự nào**; `yt-studio`
bảo đảm mỗi giai đoạn do **một vai làm** và **các vai khác duyệt độc lập** trên đúng file, trước khi đi
tiếp. Cơ chế lấy từ AWS AI-DLC (aidlc-workflows v2.12.0): người làm không tự duyệt, người duyệt chạy
riêng, vòng duyệt có giới hạn, một file trạng thái duy nhất, quay lại có giới hạn, rút bài học.

```bash
python3 studio.py init <slug> --type A|Q|S [--scope nhanh|chuan|tai-lieu] [--factual] --title "..." --thumb "..."
python3 studio.py next <slug>                     # đang ở đâu, thiếu file gì, lệnh kế tiếp
python3 studio.py task <slug>                     # việc của người làm: bước, phát hiện cần sửa, bài học
python3 studio.py sense <slug>                    # chạy cảm biến của giai đoạn hiện tại
python3 studio.py check-file work/<slug>/script.md   # cảm biến nhanh cho một file vừa ghi (không chặn)
python3 studio.py review <slug> <stage> <role>    # phiếu + packet cho người duyệt độc lập
python3 studio.py gate <slug>                     # mở / chờ người / đóng, kèm lý do
python3 studio.py approve <slug> <stage> --by "Tên người" [--accept-open --note ".."] [--word "đăng"]
python3 studio.py reject  <slug> <stage> --by "Tên người" --reason "..."
python3 studio.py skip    <slug> <stage> --by "Tên người" --reason "..."   # chỉ giai đoạn tùy chọn của phạm vi
python3 studio.py loopback <slug> <stage> --reason "..." [--by "Tên người"]
python3 studio.py learn <slug> <stage> --role <vai> --rule "..." [--forbid REGEX --file F [--first-words N] [--blocking]]
python3 studio.py board <slug>  |  log <slug> --tail 20  |  lesson list --role <vai>
```

## Giai đoạn: người làm và người duyệt
| Giai đoạn | AGENTS.md | Người làm (lead) | Người duyệt | Cảm biến chặn | Cổng (phạm vi chuẩn) |
|---|---|---|---|---|---|
| Ý đồ `y-do` | Pha 1 | Đạo diễn | Câu chữ, Biên kịch | `brief-check` (khi có brief) | **người**: chọn đề tài + góc nhìn (điều kiện của bước 1.2, không phải chỗ dừng thứ tư) |
| Kịch bản `kich-ban` | Pha 2 + 🔒 claims | Biên kịch | Đạo diễn, Câu chữ, Bản quyền, Giọng nói | `claims.py check` (video dựa trên dữ kiện), `trace` | tự động |
| Thiết kế `thiet-ke` | Pha 3 tới ⏸ Dừng 1 | Hình ảnh | Đạo diễn, Giọng nói, Bản quyền | prompts (không bắt AI vẽ bản đồ/biểu đồ), `assets.md`, `trace` | **người** = Dừng 1 |
| Dựng `dung` | Pha 3 tới `final.mp4` | Dựng phim | Đạo diễn, Hình ảnh, Giọng nói, Câu chữ, Bản quyền | `assemble.py check`, `trace` | tự động |
| Đóng gói `dong-goi` | Pha 4 + 🔒 chính sách | Câu chữ | Đạo diễn, Hình ảnh, Bản quyền | `policy.py`, kế hoạch upload, `trace` | **người** = Dừng 2 |
| Phát hành `phat-hanh` | Pha 5 | — | — | `policy.py`, kế hoạch upload, `trace` | **người nói "đăng"** = Dừng 3 |
| Vận hành `van-hanh` | Pha 6 | Đạo diễn | — | — | ghi bài học |

Loại S bỏ kịch bản và thiết kế. Người làm không bao giờ có tên trong danh sách duyệt giai đoạn của mình.
Danh mục kiểm từng vai: `roles/<vai>.md` (mỗi file có phần "khi làm lead" và "khi duyệt"). Cảm biến còn
lại (nhịp, độ to, phụ đề, thumbnail, tiêu đề...) là **advisory**: hiện trong phiếu duyệt, không chặn.
Sửa vai, cảm biến, giai đoạn: `stages.json`.

## Phạm vi (độ sâu)
| | `nhanh` (Short, tin nóng) | `chuan` (mặc định) | `tai-lieu` (đầu tư, nhạy cảm; = `--strict`) |
|---|---|---|---|
| Cổng người | ý đồ + Dừng 3 | ý đồ, Dừng 1, 2, 3 (đúng `AGENTS.md`) | thêm kịch bản và dựng |
| Người duyệt | vai lõi (`core`) | mọi vai | mọi vai |
| Kiểu duyệt | advisory, 1 lượt | cổng tự động: adversarial; cổng người: advisory | adversarial ở mọi cổng |
| Duyệt độc lập | cho phép `inline` | bắt buộc `subagent` | bắt buộc `subagent` |
| Có thể `skip` | thiết kế, vận hành | — | — |

`nhanh` = người dùng nói "không cần hỏi": bỏ Dừng 1 và 2, **không bao giờ bỏ Dừng 3**.

## Một giai đoạn chạy thế nào
1. **Làm.** `task` in việc của người làm: các bước, phát hiện vòng trước cần sửa, bài học cũ, và nhật ký
   `studio/memory/<stage>.md` (diễn giải, chỗ làm khác hướng dẫn, đánh đổi, câu hỏi mở). Người làm ghi nhật
   ký; người duyệt không được đọc nó.
2. **Đo.** `sense` chạy cảm biến, lưu `studio/evidence/<stage>.json` kèm vân tay mọi file. Mỗi cảm biến có
   `severity` (blocking / advisory / blocking_if_factual), `timeout`, `fire_on` (`gate`, hoặc cả `write`
   cho `check-file`). Cảm biến `trace` (`trace.py`) kiểm các file còn khớp nhau: lời hứa của tiêu đề có
   trong mở đầu/kết kịch bản, mỗi `[ON SCREEN]` có prompt hoặc file bản đồ/biểu đồ, giọng đọc đúng kịch
   bản hiện tại, cảnh trong timeline còn file, `final.mp4` dài bằng giọng đọc, mọi nguồn claims có trong
   mô tả, chapters nằm trong video, file phụ đề tồn tại.
3. **Duyệt độc lập.** Với mỗi vai duyệt: `review` tạo hai file trong `studio/reviews/`:
   - `<stage>.<vai>.packet.md`: **toàn bộ prompt** cho người duyệt (danh mục của vai, đường dẫn file thật,
     số đo của cảm biến thuộc vai đó, bài học cũ, phát hiện vòng trước).
   - `<stage>.<vai>.md`: phiếu để ghi `- [P1|P2|P3] vị trí: vấn đề → cách sửa`, `VERDICT: PASS|CHANGES|BLOCK`,
     `DISPATCH: subagent|inline`.

   Agent chính **giao packet cho một sub-agent riêng** (Kiro: một workflow/agent; Claude Code: Task tool;
   nơi khác: một phiên mới) với packet là prompt duy nhất. Người duyệt không đọc `studio/memory/` và phiếu
   của vai khác. Phạm vi `chuan` và `tai-lieu` từ chối phiếu `DISPATCH: inline`. PASS mà còn P1 là không
   hợp lệ.
4. **Cổng.** `gate` đo lại trên file hiện tại. Cổng **đóng** khi thiếu file, cảm biến chặn lỗi, phiếu
   thiếu/cũ (file đổi sau khi duyệt)/không độc lập/BLOCK, CHANGES còn trong ngân sách vòng, hoặc file của
   giai đoạn đã duyệt trước bị sửa (lúc đó phải `loopback`).
   - **adversarial**: CHANGES → người làm sửa → `review ... --force` mở vòng mới (packet kèm phát hiện cũ để
     kiểm từng cái). Tối đa 3 vòng mỗi vai; hết vòng mà còn CHANGES thì cổng **chuyển lên người**: người
     chấp nhận (`approve --accept-open --note "vì sao"`) hoặc trả lại (`reject`).
   - **advisory**: một lượt; CHANGES không chặn mà hiện cho người quyết ở cổng.
5. **Người.** Cổng người: agent đưa người dùng file + các phiếu + điểm còn mở, chờ họ đồng ý rồi mới
   `approve --by "<tên người>"`. Tool từ chối `--by` là agent (auto, agent, ai, kiro, claude...). Cổng phát
   hành cần `--word "đăng"`; chỉ sau đó mới chạy `yt-upload ... --yes`. `reject` của người đưa giai đoạn
   về `[R]` và mở ngân sách vòng duyệt mới. `--override --note` (duyệt dù cổng đóng) chỉ khi người dùng
   quyết, được ghi vào nhật ký, và không dùng được ở phát hành.

## Quay lại (loop-back)
Sửa một file của giai đoạn đã duyệt: `loopback <slug> <stage> --reason "..."`. Giai đoạn đó về `[R]`, phải
duyệt lại; các giai đoạn sau đã duyệt chuyển sang **re-verify**: nếu file của chúng không đổi và không có
phát hiện mới (ngoài những điểm người đã chấp nhận), `gate` tự duyệt lại mà không cần phiếu mới. Agent tự
quay lại tối đa **3 lần mỗi video**; lần thứ tư phải hỏi người. Quay lại do người yêu cầu (`--by "Tên"`)
không tính. Lịch sử: `studio/loopback.md`. (`reopen` là tên cũ của lệnh này.)

## Trạng thái: một nguồn duy nhất
`studio/state.json` là nguồn; `work/<slug>/STATUS.md` **tự sinh** sau mỗi lệnh (đừng sửa tay), cùng mẫu với
`AGENTS.md`, sáu ký hiệu: `[ ]` chưa làm · `[-]` đang làm / re-verify · `[?]` chờ người · `[R]` bị trả lại ·
`[x]` xong · `[S]` bỏ qua. `board` in bảng giai đoạn × vai (LEAD, PASS2 = PASS ở vòng 2, `*` = phiếu cũ).
Nhật ký kiểm toán: `studio/audit.jsonl` (`log`).

## Học qua từng video
Khi một giai đoạn bị sửa (bị `reject` hoặc có vòng duyệt thứ hai), `approve` nhắc **nghi thức rút bài học**:
hỏi người dùng, bằng lời của họ, lần sau có áp dụng không. Có thì:
```bash
studio.py learn <slug> kich-ban --role bien-kich --rule "Không mở đầu bằng lời chào" \
  --forbid "^(xin chào|chào các bạn)" --file script.md --first-words 20 --blocking
```
- Chỉ `--rule`: luật hiện trong packet của vai đó ở video sau (`lessons.md` ở gốc repo).
- Thêm `--forbid` / `--require` + `--file`: thành **cảm biến học được** (`learned-sensors.json`), chạy ở
  `sense` và `check-file`; `--blocking` cho phép nó chặn cổng.
- `--all-channels`: lưu vào `~/.config/yt-skills/` để dùng cho mọi kênh.
Ở vận hành (ngày 7 và 28, sau `yt-analytics`, `yt-retention`) đạo diễn ghi 1-3 luật theo số đo thật.

## Giữ token thấp
Mỗi packet chỉ chứa số đo của vai đó (tối đa 3000 ký tự mỗi cảm biến). Xem video bằng ảnh tổng hợp trong
`studio/sheets/` (một khung mỗi cảnh), không đọc cả transcript. Mỗi vai chỉ đọc `roles/<vai>.md` của mình.
Phạm vi `nhanh` dùng vai lõi để giảm số lượt duyệt.

## Giới hạn
- Cảm biến đo được nhịp, độ to, định dạng, nguồn, độ khớp giữa các file, chính sách bằng từ khóa; **không
  đo được** ý tưởng có hay không, giọng có truyền cảm không, ảnh có đẹp không. Đó là việc của người duyệt.
- Sub-agent duyệt vẫn là mô hình ngôn ngữ, có thể cùng điểm mù với người làm. Với video quan trọng dùng
  `tai-lieu` và để người thật duyệt ít nhất vai đạo diễn và bản quyền.
- Không chuyển sang: các phần chỉ dành cho phần mềm của AI-DLC (đơn vị DAG, IaC, CI/CD, agent của AWS).

## The gate
Không đăng gì. Chỉ `yt-upload --yes` sau `approve ... phat-hanh --word "đăng"`. Kết thúc mỗi lượt bằng
`board` và câu hỏi của cổng đang chờ.
