# Deutsch Tracker — theo dõi học tiếng Đức

Bạn học với Claude/ChatGPT; công cụ chỉ lưu kết quả và tổng hợp, không gọi AI,
không cần mạng khi sử dụng. Dữ liệu riêng ở `D:\Language\Germany`.
Chỉ Excel được xuất ra để xem, không sửa Excel để cập nhật dữ liệu.

## Người học mới: để AI đánh giá trước khi bắt đầu

Hãy nhờ AI đánh giá năng lực tiếng Đức trước, rồi thống nhất mức khởi đầu và kế hoạch học. AI hỏi mục tiêu/kinh nghiệm, đưa từng bài ngắn và đánh giá riêng sáu kỹ năng; không suy cả sáu mức từ một bài viết. Các mức A1 trong `config.yaml` chỉ là giá trị khởi tạo, chưa phải trình độ của bạn.

Kỹ năng thiếu bằng chứng được ghi là chưa đánh giá. Listening/Speaking là nhật ký tự báo cáo; không suy khả năng nghe hoặc phát âm từ câu trả lời bằng chữ. Mức AI đề xuất là ước lượng học tập. Với hồ sơ mới chưa có lịch sử, agent giải thích và chỉ đặt mức ban đầu khi bạn đồng ý; hồ sơ đã học phải giữ lịch sử và dùng quy trình xác nhận đổi mức.

Xem [quy trình bắt đầu chung](../README.md). Khi AI agent có quyền workspace, bạn chỉ trò chuyện và làm bài; agent tự xử lý cấu hình đường dẫn, kiểm tra môi trường và lưu kết quả thật. Các hướng dẫn chạy lệnh/copy bên dưới dành cho thao tác kỹ thuật hoặc chat không có quyền workspace; bạn không phải làm chúng trong buổi học có agent quản lý. Ví dụ trong tài liệu không được nhập thành kết quả học.

**Quy ước ngôn ngữ:** file dành cho AI (`AGENTS.md`, spec kỹ thuật, `prompts/`,
`reference/`, `state.md`, kế hoạch `*-ai.md`) dùng tiếng Anh ngắn gọn.
Bạn cứ dán nguyên văn; AI vẫn phải giải thích bằng tiếng Việt và cho ví dụ tiếng Đức.
README, thông báo lệnh, kế hoạch và báo cáo để bạn đọc dùng tiếng Việt.
Nội dung học đã lưu và nghĩa từ tiếng Việt được giữ nguyên.

## Khởi chạy khi đang ở thư mục khác

Dùng đường dẫn đầy đủ tới `run.bat` của dự án Germany trong PowerShell; không cần chuyển thư mục trước:

```powershell
& "D:\Language\Germany\run.bat" --help
& "D:\Language\Germany\run.bat" state writing
```

Khi đã ở thư mục dự án, dùng `.\run.bat doctor`. Nếu chuyển dự án sang nơi khác, thay đường dẫn trong lệnh. `run.bat` dùng lại `run.cmd`, giữ cách tìm Python, tham số và mã thoát; launcher cũ vẫn hoạt động. Sao chép đầy đủ thư mục dự án, gồm package Python và các launcher, khi chuyển máy.

Nếu gõ `python tracker.py` ở nơi không có tracker.py, lỗi xuất hiện trước khi mã tracker chạy; thông báo đó thuộc Python và có thể vẫn là tiếng Anh. Dùng đường dẫn đầy đủ tới run.bat ở trên để tránh trường hợp này. Không đổi PATH hoặc cài lại Python chỉ để sửa lỗi thư mục. Khi tracker đã được nạp, thông báo thiếu cấu hình/gói chương trình được viết bằng tiếng Việt và có lệnh run.bat cụ thể.

## Một file context cho mỗi kỹ năng

Khi chat có quyền workspace, AI tự tạo/đọc context và lưu kết quả; bạn chỉ cần trò chuyện, làm bài và cung cấp dữ kiện tự báo cáo. Với chat không có quyền đọc file, tạo gói trước buổi học rồi chỉ dán nội dung một file:

```powershell
.\run.bat context writing
```

File tạo ra là `progress/context-writing.md`. Thay writing bằng grammar, vocabulary, reading, listening hoặc speaking để có file tương ứng. Mỗi lần tạo sẽ làm mới state đúng kỹ năng/cấp độ hiện tại và ghép prompt đang dùng, quy tắc chung, bảng mã, rubric Writing bắt buộc nếu cần, cấu hình kỹ năng và ngày/múi giờ. Các tài liệu đã nhúng nguyên bản không bị chèn thêm lần nữa. Không cần dán thêm prompt/state/rubric riêng.

Gói mang theo checkpoint đang chờ của đúng kỹ năng và bài dài được lưu qua task_path; không trộn buổi khác hoặc chép lại buổi đã saved. Tài liệu bắt buộc thiếu/rỗng, checkpoint mơ hồ hay đường dẫn ngoài dự án sẽ báo lỗi và giữ gói cũ. File riêng của bạn trùng tên không bị ghi đè. Gói không tự nhập inbox, chấm bài hoặc đổi mức. Tạo lại trước buổi mới để ngày/state không cũ; khi người học chỉ định ngày khác thì dùng @date đúng ngày buổi học.

## 1. Cài đặt lần đầu (Windows 10/11)

1. Cài Python **3.10 trở lên** từ [python.org](https://www.python.org/downloads/windows/).
   Trong trình cài, đánh dấu **Add python.exe to PATH**. Đóng rồi mở lại PowerShell.
2. Mở File Explorer, vào `D:\Language\Germany`. Nhấn thanh địa chỉ, gõ
   `powershell`, Enter. Cửa sổ lệnh sẽ mở đúng thư mục.
3. Chạy lần lượt (dán từng dòng rồi Enter):

   ```powershell
   python --version
   python -m pip install -r requirements.txt
   python tracker.py init
   python tracker.py doctor
   ```

   Nếu báo `python` không tìm thấy hoặc mở Microsoft Store, nhấp đúp
   **install.cmd** để tạo môi trường `.venv` riêng và cài ba thư viện.
   Sau đó dùng các lệnh tiện dụng bên dưới. Máy hiện tại đã có Python và thư viện;
   có thể dùng `run.cmd` ngay, không cần cài lại.

4. Cách chạy tiện dụng trong PowerShell:

   ```powershell
   .\run.cmd init
   .\run.cmd doctor
   .\run.cmd status
   ```

   `run.cmd` tự tìm Python thật, tránh alias Microsoft Store. Mọi ví dụ
   `python tracker.py ...` trong hướng dẫn đều có thể thay bằng `.\run.cmd ...`.
   Không phải mở file `.py` để sửa code. Các thư mục A1..C1 có sẵn được giữ nguyên;
   cấu trúc công cụ dùng là `Kỹ năng\Mức`, ví dụ `Writing\A1`.

## 2. Một buổi học Writing từ đầu đến cuối

1. Chạy `.\run.bat context writing`.
2. Trong chế độ dán file dự phòng, dán duy nhất `progress/context-writing.md` vào chat.
   Gói đã có prompt, state đúng mức, quy tắc chung, rubric, ghi chú tiếng Đức và bảng mã lỗi.
   Khi có workspace, AI tự thực hiện; không cần đọc Excel/DB hay dán thêm file riêng.
3. Nói với AI: “Hôm nay tôi có 15 phút. Hãy chọn một bài luyện dựa vào state.”
   Khi bận, chỉ viết **3 câu**. Tự làm bài, nhờ AI sửa và tổng kết.
4. Sao chép khối kết quả cuối câu trả lời của AI vào `inbox.txt` bằng Notepad,
   lưu **UTF-8**. Đây là ví dụ định dạng, hãy dùng kết quả học thật của bạn:

   ```text
   @date YYYY-MM-DD
   WRITE | 30 | 3 | 15 | grammar=2,vocabulary=3,clarity=3 | grammar | same
   ERR | grammar | G-CASE-DAT | mit der Mann | mit dem Mann | Ich spreche mit dem Mann. | 1 | writing
   ISSUE | grammar | Nhầm Dativ sau mit | open
   ```

5. Chạy `python tracker.py ingest`. Đọc tóm tắt: đã thêm / dòng lỗi / đã có bỏ qua.
   Dòng thành công chuyển vào archive; dòng lỗi còn ở inbox và có lý do trong
   `data\inbox_errors.txt`. Sửa dòng lỗi rồi chạy lại, không cần xóa database.
6. Chạy `python tracker.py state writing` để có bộ nhớ cho buổi sau.
   Mở `Writing\A1\tracking.xlsx` nếu muốn xem thống kê chi tiết. Đóng Excel
   trước lần xuất sau; nếu quên, dữ liệu DB vẫn được lưu.

Mỗi khối inbox của một buổi phải mở đầu bằng `@date YYYY-MM-DD` với ngày học thực tế. Buổi hôm nay dùng ngày địa phương theo cấu hình, trừ khi bạn chỉ định ngày khác; không lấy ngày cũ trong state làm hôm nay. Để tương thích dữ liệu cũ, thiếu @date vẫn được nhập theo ngày mặc định nhưng ingest in cảnh báo tiếng Việt, nêu rõ ngày đang dùng. Khi phục hồi lượt nhập bị gián đoạn, bản ghi đã lưu giữ ngày gốc và không nhập trùng. Nếu nhập kết quả ngày cũ, dùng ngày của buổi đó. Các dòng
phía dưới cùng ngày cho đến `@date` tiếp theo. Script có thể giữ lại dòng `@date`
sau ingest; buổi mới phải thêm @date với ngày học thực tế trước khi dán bản ghi mới.

## 3. Tất cả lệnh

Chạy trong `D:\Language\Germany`. Thêm `--help` sau lệnh để xem cách dùng.

| Lệnh | Khi dùng |
|---|---|
| `python tracker.py init` | Tạo phần còn thiếu; chạy lại không ghi đè file có sẵn |
| `python tracker.py doctor` | Kiểm tra cấu hình, DB, thư viện, thư mục, quyền ghi |
| `python tracker.py ingest` | Nhập inbox; cập nhật lỗi, backup ngày, xuất Excel |
| `python tracker.py watch` | Tự nhập sau khi lưu inbox và yên 3 giây; Ctrl+C để dừng |
| `python tracker.py status` | Xem mức riêng, streak, lỗi, từ đến hạn |
| `.\run.bat context writing` | Tạo một file context Writing; thay bằng kỹ năng cần dùng |
| `python tracker.py state writing` | Tạo/in bộ nhớ Writing; thay bằng kỹ năng cần dùng |
| `python tracker.py state all` | Tạo cả sáu state ở mức hiện tại |
| `python tracker.py plan` | Kế hoạch tuần tiếng Việt và bản `*-ai.md` tiếng Anh để dán cho AI |
| `python tracker.py report 2026-11` | Báo cáo tháng đó so với tháng trước |
| `python tracker.py check-level grammar` | Xem từng điều kiện làm bài kiểm tra |
| `python tracker.py promote grammar --test-passed` | Sau khi thật sự qua bài kiểm tra; nhập `y` để xác nhận |
| `python tracker.py demote grammar` | Hạ một mức khi quá sức; nhập `y` để xác nhận |
| `python tracker.py export` | Xuất Excel mọi mức đã có dữ liệu |
| `python tracker.py backup` | Tạo bản sao SQLite nhất quán cho hôm nay |

Tên kỹ năng: `grammar`, `vocabulary`, `reading`, `writing`, `listening`, `speaking`.
Mức A1 → A2 → B1 → B2 → C1; mỗi kỹ năng có mức riêng. `TEST` chỉ ghi kết quả,
không tự thay mức. Số liệu “đạt” chỉ gợi ý làm kiểm tra; cờ `--test-passed` xác nhận
bạn đã qua kiểm tra. Có thể xác nhận lên cấp dù lịch sử chưa đủ số buổi.
Không có lệnh tự lên cấp và không cần API key.

## 4. Kết quả của từng kỹ năng

Reading là HAI chat mỗi tuần theo cấu hình hiện tại (`reading.weekly_texts: 2`). Đọc hằng ngày là tự đọc, không tính thêm chat. Phút Reading trong bảng phân bổ hằng ngày là thời gian tự đọc, không phải số chat. Chỉ ghi READ khi có bài đọc và câu trả lời thực tế được chấm; không tạo kết quả hoàn thành cho việc tự đọc chưa được đánh giá.

| Kỹ năng | Prompt nguồn (đã có trong gói context) | Xem state/Excel | Dữ liệu cuối buổi |
|---|---|---|---|
| Writing | `prompts/writing.md` | `Writing/<mức>/` | WRITE, ISSUE, ERR |
| Grammar | `prompts/grammar.md` | `Grammar/<mức>/` | ERR, PASS, EXERCISE |
| Vocabulary | `prompts/vocabulary.md` | `Vocabulary/<mức>/` | VOCAB, VTEST |
| Reading | `prompts/reading.md` | `Reading/<mức>/` | READ, tùy chọn VOCAB |
| Listening | `prompts/listening.md` | `Listening/<mức>/` | LISTEN, tự chấm |
| Speaking | `prompts/speaking.md` | `Speaking/<mức>/` | SPEAK, tự chấm |

Nhật ký nghe/nói do bạn tự chấm; không nhận dạng giọng nói. Danh từ nên ghi
`der Tisch`, kèm `grammar_info` là `der Tisch, pl. die Tische`. Thiếu thông tin này
chỉ cảnh báo, vẫn lưu. Động từ tách ghi `an/rufen`; **không dùng dấu | bên trong ô**.
Giữ nguyên ä ö ü ß. `uber` khác `über`; `Straße` khác `Strasse`.

Mỗi ISSUE Writing có mã ổn định như `W-017` trong state, riêng cho từng dự án ngôn ngữ. Đóng bằng `ISSUE | W-017 | resolved`, ghi nhận lại/mở lại bằng `ISSUE | W-017 | open`; lấy mã có sẵn, không tự đặt mã. Vấn đề mới vẫn dùng `ISSUE | dimension | text | open`; định dạng cũ được giữ tương thích. Schema 1 tự chuyển sang 2 khi mở DB, cấp mã cho vấn đề cũ, giữ nguyên lịch sử và biên nhận; làm mới state hoặc nhập lùi ngày không đổi mã.

Tham khảo đủ mọi thẻ ở `tests/fixtures/all_tags.txt` và mục 6 trong
`CODEX_SPEC_germany_tracker.md`. Fixture chứa dòng cố ý sai, **không chép toàn bộ
vào inbox học thật**. Cùng một dòng cùng ngày chỉ lưu một lần; để ghi một lượt làm
khác cùng ngày, cung cấp câu/nguồn/chủ đề khác phù hợp, không sửa số liệu giả.

## 5. Cấu hình, lịch sử và file quan trọng

Giới hạn state Vocabulary: tối đa 5 từ ôn và 5 từ hay quên; cấu hình ít hơn vẫn được giữ, giá trị cũ 15 hoặc lớn hơn được hạ xuống 5 kèm cảnh báo. Chỉ rút phần hiển thị từ/nghĩa; không xóa từ, đổi lịch ôn hoặc giảm số đếm đến hạn. Nội dung đầy đủ còn trong DB, không dùng từ bị cắt làm khóa VTEST. Kích thước không tăng theo toàn bộ lịch sử, nhưng vẫn có thể dao động vì nội dung và số chữ số trong thống kê.

Mở `config.yaml` bằng Notepad. Thường chỉ cần sửa `levels` từng kỹ năng, hoặc
`weekly_plan.minutes_per_day`. Nếu đổi mức trong quá trình học nên dùng promote/
demote để có lịch sử. Dùng dấu cách, không dùng Tab trong YAML. Thiếu khóa sẽ
cảnh báo và dùng mặc định. Không đổi root sang thư mục ngôn ngữ khác.

Theo quyết định ngày 28/11/2026, lỗi được FIXED khi **4 tuần không sai lại** và
đã làm đúng ít nhất **2 lần cách nhau 7 ngày** sau lần sai gần nhất. Bài tập đạt
90% tính là một pass. Sai lại sau FIXED thành REOPENED. PRACTICING là mục đang
được chọn trong kế hoạch tuần; tuần mới script tính lại theo lịch sử.
Kho từ có ngăn nhận ra và dùng độc lập; đúng lên ngăn, sai về 1. Khi dùng sai từ
đã biết trong Writing, lịch dùng từ đó đến hạn ngay hôm sai.

- `data/tracker.db`: dữ liệu chính, không xóa. Không chỉnh bằng Excel.
- `data/inbox_archive/`: bản sao có ngày gốc, giữ để đối chiếu.
- `data/inbox_errors.txt`: lý do dòng sai; sửa **inbox.txt** rồi nhập lại.
- `data/backups/tracker-YYYY-MM-DD.db`: bản đầu tiên của mỗi ngày; giữ 14 bản.
- `progress/`: kế hoạch tuần tiếng Việt; bản `plan-YYYY-Www-ai.md` tiếng Anh cho AI;
  báo cáo tháng và lịch sử đổi mức tiếng Việt.
- `reference/error_codes.md`: bảng mã riêng tiếng Đức; bạn có thể tự bổ sung.
- `reference/rubrics/`: rubric 6 chiều và ghi chú tiếng Đức.
- `Kỹ năng/<mức>/state.md`: ghi lại khi chạy state cho mức hiện tại.
- `Kỹ năng/<mức>/tracking.xlsx`: xuất dữ liệu mức đó; không xóa lịch sử mức cũ.

Bạn tự thêm bài đọc/thẻ/ghi chú vào thư mục học; công cụ không sửa các file đó.
Thẻ grammar tùy chọn lưu ở `Grammar/<mức>/cards/G-CASE-DAT.md`.

## 6. Xử lý lỗi thường gặp

- **Không tìm thấy Python:** dùng `.\run.cmd doctor`; nếu chưa cài Python hãy làm
  bước 1. Alias Store có thể tắt trong Settings → App execution aliases.
- **Thiếu yaml/openpyxl:** chạy `python -m pip install -r requirements.txt`,
  hoặc nhấp `install.cmd` rồi dùng `run.cmd` để bảo đảm cùng môi trường.
- **Excel đang mở:** đóng workbook, chạy `python tracker.py export`. Không nhập
  lại kết quả vì dữ liệu đã ở DB.
- **Mã không tồn tại:** xem `reference/error_codes.md`, yêu cầu AI dùng đúng mã.
  Ví dụ `G-CASE-DAT` hợp lệ, `G-TENSE-PRESENT` không phải mã của dự án này.
- **Inbox sai ngày/số/trường:** xem số dòng và lý do trong `data/inbox_errors.txt`;
  sửa inbox. Ngày sai sẽ chặn các dòng phía sau cho đến chỉ thị ngày hợp lệ.
- **Config sai cú pháp:** sao chép config ra file dự phòng, đối chiếu mục 4 spec
  hoặc `lang_tracker/resources/defaults.yaml`; không xóa DB để cài lại.
- **Có lệnh khác đang chạy:** đợi lệnh đó xong, hoặc Ctrl+C dừng watch rồi chạy lại.
- **Hết đĩa/quyền ghi:** giải phóng dung lượng/kiểm tra quyền, chạy lại ingest.
  Nếu DB đã commit mà archive chưa xong, inbox còn nguyên; lần sau tự bỏ trùng.
- **DB hỏng:** dừng watch và các lệnh. Sao chép cả thư mục `data` ra bản dự phòng.
  Giữ DB hỏng bằng cách đổi tên (đừng xóa). Chép bản mới nhất trong `data/backups`
  thành `data/tracker.db`, chạy doctor. Backup chỉ tới thời điểm tạo bản đó;
  đối chiếu archive sau mốc ấy và đưa kết quả thiếu vào inbox để ingest lại.

## 7. Kiểm tra phần mềm (không bắt buộc khi học)

```powershell
python -m pytest
```

Test dùng DB riêng trong `data/test_tmp`, không dùng DB học thật. Các ngưỡng
thời gian có ngày giả để kiểm thử. `docs/progress.md` ghi kết quả triển khai.
Không chia sẻ file DB/backup nếu bạn không muốn chia sẻ bài học cá nhân.

