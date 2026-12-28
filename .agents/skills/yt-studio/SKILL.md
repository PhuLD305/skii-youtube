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
bảo đảm **mỗi giai đoạn được người đúng vai duyệt trên đúng file**, trước khi đi tiếp.

```bash
python3 studio.py init <slug> --type A|Q|S [--factual] [--strict] --title "..." --thumb "..."
python3 studio.py next <slug>                    # đang ở đâu, thiếu gì, chạy gì
python3 studio.py sense <slug>                   # chạy cảm biến của giai đoạn hiện tại
python3 studio.py review <slug> <stage> <role>   # phiếu duyệt có sẵn bằng chứng
python3 studio.py gate <slug>                    # cổng: mở / chờ người / đóng (lý do)
python3 studio.py approve <slug> <stage> --by "Tên người" [--word "đăng"]
python3 studio.py board <slug>                   # bảng giai đoạn × vai
python3 studio.py reopen <slug> <stage> --reason "..."   # sửa file đã duyệt
python3 studio.py log <slug>                     # nhật ký
python3 studio.py lesson add "luật" --role cau-chu --from <slug>
```

## Giai đoạn, vai và cổng

| Giai đoạn | Theo AGENTS.md | Vai duyệt | Cảm biến (tự động) | Cổng |
|---|---|---|---|---|
| Ý đồ `y-do` | Pha 1 | Đạo diễn, Câu chữ | `brief-check` (cứng khi có brief), `title.py` | **người**: chọn đề tài + góc nhìn |
| Kịch bản `kich-ban` | Pha 2 + cổng claims | Biên kịch, Đạo diễn, Câu chữ, Bản quyền | `story.py`, `claims.py check` (cứng nếu dựa trên dữ kiện), `voice.py pace`, `policy.py` | tự động |
| Thiết kế `thiet-ke` | Pha 3 tới Dừng 1 | Hình ảnh, Giọng nói, Bản quyền | `voice.py analyze`, kiểm prompts (cứng: không bắt AI vẽ bản đồ/biểu đồ), ảnh mẫu, `assets.md` (cứng) | **người** = Dừng 1 |
| Dựng `dung` | Pha 3 tới `final.mp4` | Đạo diễn, Hình ảnh, Giọng nói, Câu chữ, Bản quyền | `assemble.py check` (cứng), `video.py info`, ảnh tổng hợp 1 khung/cảnh, độ to bản cuối, phụ đề, `policy.py` | tự động |
| Đóng gói `dong-goi` | Pha 4 + cổng chính sách | Câu chữ, Hình ảnh, Bản quyền, Đạo diễn | `title.py`, `thumb.py check`, `policy.py` (cứng), kế hoạch upload (cứng) | **người** = Dừng 2 |
| Phát hành `phat-hanh` | Pha 5 | — | `policy.py`, kế hoạch upload (cứng) | **người nói "đăng"** = Dừng 3 |
| Vận hành `van-hanh` | Pha 6 | Đạo diễn | — | ghi bài học |

Loại S (Shorts) bỏ kịch bản và thiết kế. `--strict`: mọi cổng tự động cũng cần người duyệt.
Danh mục kiểm từng vai: `roles/<vai>.md`. Thêm/bớt cảm biến, vai, giai đoạn: `stages.json`.

## Một giai đoạn chạy thế nào

1. Làm ra các file của giai đoạn theo `AGENTS.md` (ví dụ `script.md`, `script.claims.json`).
2. `sense`: chạy cảm biến, lưu `studio/evidence/<stage>.json` (kèm vân tay mọi file).
3. Với **mỗi vai** của giai đoạn: `review` tạo `studio/reviews/<stage>.<vai>.md` có sẵn số đo của các cảm
   biến của vai đó và bài học cũ (`lessons.md`). Agent đóng vai đó: đọc `roles/<vai>.md`, **xem file thật**
   (đọc kịch bản, mở ảnh tổng hợp trong `studio/sheets/`, nghe đoạn âm thanh), ghi phát hiện
   `- [P1|P2|P3] vị trí: vấn đề → cách sửa`, rồi dòng `VERDICT: PASS | CHANGES | BLOCK`.
   - Mỗi vai là một lượt duyệt riêng, không chép kết luận của vai khác.
   - PASS mà còn P1 thì tool coi là không hợp lệ.
4. `gate`: chạy lại cảm biến trên file hiện tại rồi xét. Cổng **đóng** khi thiếu file, cảm biến cứng lỗi,
   vai chưa duyệt / CHANGES / BLOCK / duyệt cũ (file đổi sau khi duyệt), hoặc file của giai đoạn trước đã
   bị sửa sau khi được duyệt. Đóng thì sửa, duyệt lại các vai bị ảnh hưởng, chạy lại `gate`.
5. Cổng tự động mở luôn khi đủ điều kiện. Cổng người: agent đưa người dùng file + các phiếu duyệt, chờ
   họ đồng ý, rồi `approve --by "<tên người>"`. Tool từ chối `--by agent`, và cổng phát hành cần
   `--word "đăng"`. Chỉ sau đó mới chạy `yt-upload ... --yes`.

`--override --note "lý do"` cho phép duyệt dù cổng đóng; lý do vào nhật ký. Chỉ dùng khi **người dùng**
quyết định, không bao giờ agent tự dùng.

## Giữ token thấp

Phiếu duyệt chỉ chứa phần số đo của vai đó (tối đa 60 dòng mỗi cảm biến). Xem video bằng ảnh tổng hợp
(một khung giữa mỗi cảnh), không đọc cả transcript. Mỗi vai đọc `roles/<vai>.md` của mình, không đọc của
vai khác.

## Học qua từng video

Ở giai đoạn vận hành (ngày 7 và 28, sau `yt-analytics`, `yt-retention`), đạo diễn ghi 1-3 luật rút ra:
`studio.py lesson add "Mở đầu bằng cảnh, không bằng bối cảnh: video X rơi 40% ở giây 20" --role bien-kich --from <slug>`.
Lần duyệt sau, luật hiện sẵn trong phiếu của vai đó. Đây là cách bộ quy trình tốt lên theo chính kênh của bạn.

## Giới hạn

- Cảm biến đo được nhịp, độ to, định dạng, nguồn, chính sách bằng từ khóa; **không đo được** ý tưởng có
  hay không, giọng có truyền cảm không, ảnh có đẹp không. Phần đó là việc của người duyệt (agent đóng vai
  hoặc người thật).
- Agent đóng 6 vai vẫn là một mô hình: dễ đồng ý với chính mình. Với video quan trọng dùng `--strict` và
  để người thật duyệt ít nhất vai đạo diễn và bản quyền.

## The gate

Không đăng gì. Chỉ `yt-upload --yes` sau `approve ... phat-hanh --word "đăng"`. Kết thúc mỗi lượt bằng
`board` và câu hỏi của cổng đang chờ.
