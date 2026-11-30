---
name: yt-style
description: >-
  Thư viện 300 phong cách hình ảnh/video (TungDV AutoFlow & AutoMuse) và cách viết prompt chuẩn cho
  Google Flow (Imagen ảnh, Veo video) hoặc tool cá nhân: chọn phong cách theo chủ đề, ghép prompt
  cho từng cảnh từ kịch bản, giữ nhân vật nhất quán. Dùng khi cần "phong cách hình ảnh", "prompt
  ảnh", "prompt video", "tạo hình cho từng cảnh", "chọn style", hoặc trước khi tạo hình bằng AI.
---
# yt-style

```bash
python3 styles.py suggest "lịch sử Bạch Đằng" --top 8      # gợi ý theo chủ đề / cảm xúc / thể loại
python3 styles.py categories                               # 18 nhóm
python3 styles.py list --category "Giải thích & kiến thức" # liệt kê (▶ = có prompt video mẫu)
python3 styles.py show tai-lieu-lich-su-photoreal          # mô tả, ảnh/video mẫu, prompt ví dụ
python3 styles.py prompt vector-phang --scene "..." --n 3 --ar 9:16
python3 styles.py scenes tai-lieu-lich-su-photoreal scenes.txt --chars chars.json -o prompts.txt
python3 styles.py scenes anime scenes.txt --video --seconds 8 --format jsonl -o prompts.jsonl
python3 styles.py sync                                     # tải lại thư viện mới nhất từ tungdv.com
```

`styles.json` (~430 KB) chứa toàn bộ thư viện. **Không đọc file này vào context**; luôn đi qua
`suggest` / `list` / `show`.

## Prompt chuẩn gồm gì

```
[NN] <khối phong cách: chất liệu, cách dựng hình, ánh sáng, các điều cấm>
<cảnh: ai, ở đâu, ánh sáng, một khoảnh khắc cụ thể>
<bố cục: tỉ lệ khung, không chữ / logo / watermark>
```
Video (Veo) thay dòng bố cục bằng hai dòng:
```
One continuous 8-second landscape 16:9 shot. <chuyển động: một hành động + một chuyển máy>
Audio: <âm thanh nền>. No dialogue, no narration, ... do not render it.
```
`[NN]` là số cảnh, chỉ dùng để khớp file tạo ra với cảnh; prompt đã dặn model không vẽ số này.
Khối phong cách giữ nguyên từ thư viện; chỉ dòng cảnh (và chuyển động, âm thanh) thay đổi theo video.

## Quy trình

1. **Chọn phong cách** (`suggest` → `show`). Đưa người dùng 2-3 lựa chọn kèm link ảnh/video mẫu
   từ `show`, để họ chọn. Một phong cách cho cả video; kênh dạng series nên giữ một phong cách
   cho cả series để người xem nhận ra.
2. **Chia cảnh** từ kịch bản (`yt-script`, các dòng `[ON SCREEN: ...]`):
   - video dựng bằng ảnh: một ảnh cho mỗi 4-6 giây lời đọc (150 từ/phút → khoảng 12-15 ảnh/phút);
   - video Veo: mỗi clip 8 giây, một hành động.
3. **Viết `scenes.txt`**: mỗi dòng một cảnh, **bằng tiếng Anh**, cụ thể và nhìn thấy được. Video
   thì thêm chuyển động và âm thanh trên cùng dòng: `cảnh || chuyển động || âm thanh`.
4. **`chars.json`** cho nhân vật lặp lại: `{"Ngo Quyen": "Vietnamese commander in his forties,
   short black beard, dark brown lamellar armour over an indigo robe"}`. Cảnh nào nhắc tên thì mô
   tả cố định được nối vào, để nhân vật giống nhau giữa các cảnh. Có ảnh mẫu nhân vật thì gán làm
   tham chiếu trong Google Flow; mô tả chữ và ảnh mẫu bổ sung cho nhau.
5. **`scenes ... -o`** ra file vào `work/<slug>/`: `prompts.txt` (các khối cách nhau một dòng
   trống, dán thẳng vào Flow) hoặc `prompts.jsonl` (`{"n", "style", "ar", "video", "prompt"}`, cho
   tool cá nhân). Shorts: `--ar 9:16`.
6. Xem kết quả, tạo lại riêng cảnh hỏng (`prompt KEY --scene ... --n 7`), không tạo lại cả bộ.

## Viết dòng cảnh tốt

- **Chủ thể + hành động + bối cảnh + ánh sáng/thời điểm + khung hình**, một khoảnh khắc:
  "Soldiers drive sharpened wooden stakes into a muddy riverbed at low tide, grey dawn light, wide shot."
- Một ý mỗi cảnh. Hai hành động thì tách hai cảnh.
- Không yêu cầu chữ trong hình: tiêu đề, số liệu, phụ đề thêm khi dựng (`yt-video`). Model vẽ chữ sai.
- Không dùng tên thương hiệu, logo, người thật còn sống, nhân vật có bản quyền.
- Chuyển động video: một chuyển động của chủ thể và một chuyển máy (push-in, pan, hold), có điểm
  dừng ở cuối. Âm thanh chỉ là âm nền; lời đọc làm riêng, nên prompt luôn cấm thoại.

## Theo chủ đề

- **Lịch sử** (`yt-history`): ghi rõ thời kỳ, trang phục, vũ khí, kiến trúc đúng thời trong dòng
  cảnh; không để model tự đoán ("10th-century Vietnamese", không chỉ "ancient Asian"). Phong cách
  chân thực (`tai-lieu-lich-su-photoreal`) cho ra hình trông như ảnh thật: ghi "Ảnh minh họa AI"
  trên màn hình. Phong cách hội họa (sơn dầu, khắc gỗ, tranh lụa) ít bị nhầm là tư liệu thật hơn.
- **Kinh tế, khoa học** (`yt-economics`, `yt-science`): nhóm "Giải thích & kiến thức" (vector phẳng,
  bảng đen phấn, bản vẽ kỹ thuật) cho hình minh họa khái niệm. **Biểu đồ và số liệu không tạo bằng
  AI**: dùng `yt-research/chart.py`, vì model vẽ số và tỉ lệ sai.
- **Địa lý và mọi bản đồ** (`yt-geography`): **không tạo bản đồ bằng AI**. Bản đồ AI sai đường biên và
  có thể thiếu hoặc vẽ sai Hoàng Sa, Trường Sa. Dùng `geo.py`; AI chỉ dùng cho phong cảnh, con người.

## YouTube

- Hình AI **trông như thật** về người, sự kiện, địa điểm có thật: bật khai báo nội dung AI khi đăng
  (`yt-upload`). Hoạt hình, hội họa rõ ràng không thật thì không bắt buộc.
- Video chỉ gồm ảnh AI + giọng đọc theo khuôn, đăng hàng loạt, có rủi ro bị coi là "inauthentic
  content" (không được kiếm tiền). Phần giá trị phải nằm ở kịch bản, lập luận và nghiên cứu (`yt-research`).

## Nguồn thư viện

Thư viện phong cách TungDV AutoFlow & AutoMuse (https://tungdv.com/products/tungdv-auto-flow/styles),
dùng với sự cho phép của chủ sở hữu. `styles.py sync` đọc lại trang để cập nhật; kết quả hình ảnh
thay đổi theo model và dịch vụ tạo hình.

## The gate

Skill này chỉ viết prompt, không gọi dịch vụ tạo hình và không đăng gì. Kết thúc bằng đường dẫn file
prompt, số cảnh, phong cách đã chọn, và câu hỏi: **tạo hình với bộ prompt này, hay sửa cảnh nào?**
