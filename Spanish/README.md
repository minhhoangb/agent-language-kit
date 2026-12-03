# Español Tracker — sổ theo dõi học tiếng Tây Ban Nha

Công cụ chạy trên máy Windows, không tự gọi AI hay gửi bài học lên mạng. SQLite là sổ gốc; Excel chỉ để xem/lọc. Sáu kỹ năng có mức riêng; A1 là giá trị khởi tạo trước khi đánh giá đầu vào. Dữ liệu tracker nằm trong thư mục Spanish đã cấu hình.

## Người học mới: để AI đánh giá trước khi bắt đầu

Hãy nhờ AI đánh giá năng lực tiếng Tây Ban Nha trước, rồi thống nhất mức khởi đầu và kế hoạch học. AI hỏi mục tiêu/kinh nghiệm, đưa từng bài ngắn và đánh giá riêng sáu kỹ năng; không suy cả sáu mức từ một bài viết. Các mức A1 trong `config.yaml` chưa phải kết quả đánh giá của bạn.

Kỹ năng thiếu bằng chứng được ghi là chưa đánh giá. Listening/Speaking là nhật ký tự báo cáo; không suy khả năng nghe hoặc phát âm từ câu trả lời bằng chữ. Mức AI đề xuất là ước lượng học tập. Với hồ sơ mới chưa có lịch sử, agent giải thích và chỉ đặt mức ban đầu khi bạn đồng ý; hồ sơ đã học phải giữ lịch sử và dùng quy trình xác nhận đổi mức.

Xem [quy trình bắt đầu chung](../README.md). Khi AI agent có quyền workspace, bạn chỉ trò chuyện và làm bài; agent tự xử lý cấu hình đường dẫn, kiểm tra môi trường và lưu kết quả thật. Các hướng dẫn chạy lệnh/copy bên dưới dành cho thao tác kỹ thuật hoặc chat không có quyền workspace; bạn không phải làm chúng trong buổi học có agent quản lý. Ví dụ trong tài liệu không được nhập thành kết quả học.

## Khởi chạy khi đang ở thư mục khác

Dùng đường dẫn đầy đủ tới `run.bat` của dự án Spanish trong PowerShell; không cần chuyển thư mục trước:

```powershell
& "D:\Language\Spanish\run.bat" --help
& "D:\Language\Spanish\run.bat" state writing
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

## 1. Bắt đầu trên máy này

Mở thư mục `D:\Language\Spanish` trong File Explorer, bấm vào thanh địa chỉ, gõ `powershell`, Enter. Gõ từng lệnh rồi Enter:

```powershell
.\run.cmd init
.\run.cmd doctor
.\run.cmd status
```

`init` bổ sung thư mục còn thiếu và giữ file có sẵn. Thấy thông báo kiểm tra đạt là dùng được. `run.cmd` tự tìm Python đã cài, kể cả khi lệnh tắt `python` trong Windows không chạy được. Không cần sửa code.

Mọi lệnh bên dưới có thể thay `python tracker.py` bằng `.\run.cmd`. Ví dụ `python tracker.py state writing` tương đương `.\run.cmd state writing`.

## 2. Cài trên máy Windows mới

1. Cài Python **3.10 trở lên** từ trang chính thức Python. Nếu bộ cài có tùy chọn thêm Python vào PATH, bật tùy chọn đó. Mở lại Terminal sau khi cài.
2. Chép toàn bộ thư mục này đến `D:\Language\Spanish`. Không chép riêng mỗi `tracker.py`.
3. Mở PowerShell trong thư mục đó như mục 1. Kiểm tra bằng `python --version`. Nếu `python` không có, thử `py --version`; dùng `py` thay `python` trong các lệnh cài bên dưới.
4. Tạo môi trường riêng và cài ba thư viện (bước này cần mạng; sử dụng hằng ngày không cần mạng):

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --no-cache-dir -r requirements.txt
.\.venv\Scripts\python.exe tracker.py init
.\.venv\Scripts\python.exe tracker.py doctor
```

Lệnh cài thư viện chuẩn là `pip install -r requirements.txt`; cách dùng `python -m pip` ở trên đảm bảo cài đúng Python. Không cần kích hoạt môi trường; `run.cmd` ưu tiên `.venv` khi có.

Nếu chuyển dự án sang đường dẫn khác, sửa khóa `root` trong `config.yaml` trùng thư mục chứa `tracker.py`. Dùng dấu `/` trong đường dẫn YAML, ví dụ `root: D:/Language/Spanish`. Chương trình từ chối cấu hình trỏ ra ngoài dự án.

## 3. Một buổi học Writing từ đầu đến cuối

1. Tạo gói cho buổi học:

```powershell
.\run.bat context writing
```

2. Trong chế độ dán file dự phòng, dán duy nhất `progress/context-writing.md` vào chat. Gói đã chứa state đúng mức, prompt/quy tắc chung, rubric 6 chiều, ghi chú tiếng Tây Ban Nha và bảng mã đầy đủ. Khi có workspace, AI tự tạo và đọc gói; không cần dán prompt/state/rubric riêng hoặc DB/Excel.

Prompt, rubric, bảng mã dành cho AI và state dùng tiếng Anh ngắn gọn. Chúng vẫn yêu cầu AI giải thích cho bạn bằng tiếng Việt, kèm câu ví dụ tiếng Tây Ban Nha. Nghĩa từ tiếng Việt và nội dung học đã lưu được giữ nguyên.
3. Nói số phút bạn có, gửi ít nhất 3 câu. AI sẽ nhìn buổi trước, đề xuất một trọng tâm và một bài luyện. Cuối buổi AI chấm riêng 6 chiều và đưa một khối các dòng để lưu.
4. Mở `inbox.txt` bằng Notepad, dán các dòng bên trong khối code của AI; **không dán dấu ba backtick**. Lưu bằng UTF-8. Mỗi khối inbox của một buổi phải mở đầu bằng `@date YYYY-MM-DD` với ngày học thực tế. Buổi hôm nay dùng ngày địa phương theo cấu hình, trừ khi bạn chỉ định ngày khác; không lấy ngày cũ trong state làm hôm nay. Để tương thích dữ liệu cũ, thiếu @date vẫn được nhập theo ngày mặc định nhưng ingest in cảnh báo tiếng Việt, nêu rõ ngày đang dùng. Khi phục hồi lượt nhập bị gián đoạn, bản ghi đã lưu giữ ngày gốc và không nhập trùng. Ví dụ minh họa:

```text
@date 2026-11-28
ERR | grammar | G-SER-ESTAR | soy cansado | estoy cansado | Estoy cansado. | 1 | writing
WRITE | 30 | 3 | 10 | grammar=2,vocabulary=3,clarity=3 | grammar | same | buổi đầu
ISSUE | clarity | ý chưa rõ, cần ví dụ | open
```

Đây chỉ là ví dụ; dùng kết quả thật của bạn. Thay ngày và số từ/câu/phút theo buổi thật.

5. Đóng/lưu Notepad rồi chạy:

```powershell
.\run.cmd ingest
.\run.cmd state writing
```

6. Nếu có dòng lỗi, mở `data\inbox_errors.txt` xem lý do. Chỉ sửa dòng còn lại trong `inbox.txt` rồi chạy `ingest` lại. Các dòng lưu thành công đã được archive và rút khỏi inbox. Chỉ thị ngày được giữ khi còn dòng lỗi cần ngày đó, được dọn khi đã xử lý hết. Dán trùng cùng ngày được bỏ qua.
7. Xem `Writing\A1\tracking.xlsx` nếu muốn; đóng Excel trước lần nhập sau để bản xem được cập nhật.

Các kỹ năng khác dùng cùng quy trình, thay tên prompt/state. Listening và Speaking chỉ ghi nhật ký do bạn tự chấm; AI không nghe/chấm phát âm tự động.

## 4. Các lệnh thường dùng

Tất cả có `--help`, ví dụ `.\run.cmd promote --help`.

| Lệnh | Khi nào dùng / kết quả |
|---|---|
| `python tracker.py init` | Lần đầu; có thể chạy lại, không ghi đè file đã có |
| `python tracker.py doctor` | Kiểm tra thư viện, cấu hình, DB, thư mục, quyền ghi |
| `python tracker.py ingest` | Nhận dữ liệu từ inbox, cập nhật lỗi và Excel; sao lưu DB mỗi ngày |
| `python tracker.py watch` | Chờ inbox ổn định ≥3 giây sau khi lưu rồi tự nhập; Ctrl+C để dừng |
| `python tracker.py status` | Mức từng kỹ năng, chuỗi ngày viết, lỗi, từ đến hạn |
| `.\run.bat context writing` | Tạo một file context Writing; thay bằng kỹ năng cần dùng |
| `python tracker.py state writing` | Sinh/in bộ nhớ Writing ở mức hiện tại |
| `python tracker.py state all` | Sinh bộ nhớ cả sáu kỹ năng |
| `python tracker.py plan` | Kế hoạch tuần trong `progress`, chia thời gian theo mức và điểm yếu |
| `python tracker.py report 2026-11` | So tháng 11/2026 với tháng trước, báo cáo ngắn |
| `python tracker.py report 2026-11 --level A1` | Lọc dữ liệu theo mức kỹ năng tại thời điểm ghi |
| `python tracker.py check-level reading` | Giải thích từng điều kiện làm bài kiểm tra |
| `python tracker.py promote reading --test-passed` | Sau khi bạn đã qua bài kiểm tra; trả lời `y` để lên mức kế |
| `python tracker.py demote reading` | Khi thấy quá sức; trả lời `y` để giảm một mức |
| `python tracker.py export` | Xuất lại Excel cho mọi mức có dữ liệu và mức hiện tại |
| `python tracker.py backup` | Sao lưu DB ngay; giữ 14 bản theo ngày mặc định |

Tên kỹ năng: `grammar`, `vocabulary`, `reading`, `writing`, `listening`, `speaking`. Không cần lên cùng mức. Lên mức không xóa lỗi cũ hoặc lịch sử. C1 là mức cao nhất.

Lệnh `plan` tạo hai bản: `progress\plan-YYYY-Www.md` bằng tiếng Việt để bạn đọc; `progress\plan-YYYY-Www-ai.md` bằng tiếng Anh để dán cho AI. Báo cáo tháng, hướng dẫn và thông báo dòng lệnh vẫn bằng tiếng Việt. Bảng mã có bản tiếng Việt tại `reference\error_codes_vi.md` để tra cứu.

Khi hỏi đổi mức, `y` là đồng ý; `n` hoặc câu trả lời khác là hủy. Không có `--test-passed` thì lệnh lên cấp bị từ chối trước khi hỏi. Số liệu đủ điều kiện chỉ gợi ý làm kiểm tra; xác nhận đã thi đỗ của bạn là quyết định cuối cùng, kể cả khi lịch sử thống kê chưa đủ.

## 5. Inbox và từ vựng

Mỗi dòng có một thẻ, các trường cách nhau bằng `|`. Nội dung trường dùng `/` thay `|`. Dòng bắt đầu `#` là ghi chú; `@date 2026-11-28` đặt ngày cho các dòng tiếp theo. Không sửa ngày thật để tạo streak.

Các thẻ hỗ trợ: `ERR`, `PASS`, `WRITE`, `ISSUE`, `VOCAB`, `VTEST`, `READ`, `EXERCISE`, `LISTEN`, `SPEAK`, `TEST`. Mỗi prompt có cú pháp cần dùng. Định dạng đầy đủ nằm ở [mục 3 — Inbox protocol](docs/CODEX_SPEC_spanish_tracker.md#3-inbox-protocol); mục 6 của đặc tả là Grammar và lỗi từ vựng.

```text
@date YYYY-MM-DD
VOCAB | la mano | noun | bàn tay | Mi mano está limpia. | A1 | reading | la mano (f)
VTEST | la mano | recognize | pass
VTEST | la mano | use | fail
```

Nhập VOCAB trước VTEST. Danh từ nên kèm mạo từ và giống; thiếu vẫn lưu nhưng có cảnh báo. Dấu được giữ nguyên: `esta` và `está` khác nhau. `recognize` và `use` có lịch riêng; đúng lên ngăn, sai về ngăn 1. Nếu dùng sai từ đã có, ngăn use về 1 và cần ôn ngay. Từ vượt mức vẫn lưu, chưa được chọn ôn. Giới hạn từ mới/tuần áp dụng cho gợi ý kế hoạch, không chặn bạn lưu từ.

PASS chỉ cho mục lỗi đã có. Nếu một cụm khớp nhiều mục, sửa thành mã/cụm đủ rõ; công cụ không tính đúng nhầm. EXERCISE grammar đạt ngưỡng sẽ tự tạo lần pass cho mã; không ghi thêm PASS cho cùng bài.

## 6. Cấu hình và cách tính

Reading là HAI chat mỗi tuần theo cấu hình hiện tại (`reading.weekly_texts: 2`). Đọc hằng ngày là tự đọc, không tính thêm chat. Phút Reading trong bảng phân bổ hằng ngày là thời gian tự đọc, không phải số chat. Chỉ ghi READ khi có bài đọc và câu trả lời thực tế được chấm; không tạo kết quả hoàn thành cho việc tự đọc chưa được đánh giá.

Giới hạn state Vocabulary: tối đa 5 từ ôn và 5 từ hay quên; cấu hình ít hơn vẫn được giữ, giá trị cũ 15 hoặc lớn hơn được hạ xuống 5 kèm cảnh báo. Chỉ rút phần hiển thị từ/nghĩa; không xóa từ, đổi lịch ôn hoặc giảm số đếm đến hạn. Nội dung đầy đủ còn trong DB, không dùng từ bị cắt làm khóa VTEST. Kích thước không tăng theo toàn bộ lịch sử, nhưng vẫn có thể dao động vì nội dung và số chữ số trong thống kê.

Mở `config.yaml` bằng Notepad. Đừng đổi tên khóa; dùng khoảng trắng, không dùng Tab. Các mục thường sửa:

- `levels`: mức riêng từng kỹ năng. Dùng lệnh promote/demote để có lịch sử; sửa tay chỉ phù hợp lúc thiết lập ban đầu.
- `weekly_plan.minutes_per_day`: tổng thời gian mỗi ngày; mặc định 60.
- `weekly_plan.min_daily_writing_sentences`: mặc định 3 câu.
- `variety`: mặc định `es-419`, cũng hỗ trợ `es-ES`. State hiện tại được ưu tiên nếu prompt cũ ghi biến thể khác.
- Ngưỡng từng module, khoảng ôn, hệ số ưu tiên và số bản backup đều có trong config.

Khóa thiếu/giá trị không an toàn sẽ có cảnh báo và dùng mặc định. YAML hỏng hoặc `root` sai thì dừng trước khi nhập dữ liệu. `init` không tự sửa đè config/prompts bạn đã chỉnh.

Các lựa chọn để hiểu số liệu:

Mỗi ISSUE Writing có mã ổn định như `W-017` trong state, riêng cho từng dự án ngôn ngữ. Đóng bằng `ISSUE | W-017 | resolved`, ghi nhận lại/mở lại bằng `ISSUE | W-017 | open`; lấy mã có sẵn, không tự đặt mã. Vấn đề mới vẫn dùng `ISSUE | dimension | text | open`; định dạng cũ được giữ tương thích. Schema 1 tự chuyển sang 2 khi mở DB, cấp mã cho vấn đề cũ, giữ nguyên lịch sử và biên nhận; làm mới state hoặc nhập lùi ngày không đổi mã.

- ISSUE gắn ngày; format không có mã buổi. Nếu học nhiều lượt cùng ngày, nên gộp thành một WRITE để vấn đề lặp phản ánh rõ nhất. Theo đặc tả, mỗi WRITE cùng ngày đều tham chiếu toàn bộ ERR source=writing ngày đó.
- Chuỗi ngày viết tính liên tục đến hôm nay, hoặc hôm qua nếu hôm nay chưa viết. Tuần bắt đầu thứ Hai. Chạy plan vào Chủ nhật sẽ lập tuần kế tiếp.
- Điều kiện Grammar cần có bài tập làm bằng chứng trong từng tuần; Vocabulary kiểm tra số từ dùng được duy trì từng ngày trong các tuần yêu cầu. Lịch sử vẫn giữ khi đổi mức.
- Reading/Listening lưu riêng mức bài/nguồn và mức kỹ năng lúc nhập.
- Báo cáo nhớ sau 7/30 ngày chỉ tính lượt ôn cách lượt trước cùng chế độ ít nhất 7/30 ngày; chưa đủ mẫu sẽ ghi “chưa có”. Báo cáo tháng tổng hợp mọi mức để so tổng hoạt động; điều kiện lên cấp dùng mức hiện tại.
- State dưới 350 từ; kế hoạch/báo cáo thiết kế ngắn khoảng một trang, số trang in thực tế phụ thuộc phông/cỡ giấy của ứng dụng mở Markdown.

## 7. Dữ liệu, sao lưu và sửa lỗi

`data\tracker.db` là dữ liệu chính. Không sửa DB bằng Excel. Chép cả thư mục Spanish nếu muốn sao lưu thủ công toàn bộ, gồm config, prompt, thẻ và lịch sử. Backup tự động chỉ sao lưu DB; mỗi ngày một bản, lệnh backup chủ động cập nhật bản hôm đó. Giữ 14 bản theo ngày mặc định.

| Thông báo / tình huống | Cách xử lý |
|---|---|
| Không tìm được python | Dùng `.\run.cmd`; nếu chưa có Python thì làm mục 2 |
| Thiếu yaml/openpyxl | Cài `requirements.txt` bằng đúng Python đang chạy, xem mục 2 |
| Mã lỗi không hợp lệ | Dùng mã trong `reference\error_codes.md`, chẳng hạn G-SER-ESTAR; không dùng G-TENSE-PRESENT |
| Điểm hoặc ngày sai | Sửa dòng còn trong inbox; xem lý do tiếng Việt ở inbox_errors.txt |
| Excel đang mở | Đóng file rồi `.\run.cmd export`; dữ liệu nhập đã lưu trong DB |
| Một lệnh khác đang chạy | Chờ lệnh đó xong; watch và lệnh nhập cùng lúc không ghi chồng |
| Không có dữ liệu trong state | Chưa nhập buổi học ở mức này; kiểm tra config và status |
| DB hỏng/không mở được | Dừng watch, giữ bản DB lỗi, phục hồi từ backup như bên dưới |
| Đang nhập thì máy tắt | Chạy ingest lại; hash và nhật ký phục hồi ngăn nhập trùng, kể cả qua ngày hôm sau |
| Có inbox_pending.json / level_change_pending.json | Đừng xóa vội; chạy lại để chương trình tự hoàn tất. Nếu báo file đã sửa tay, chép cả inbox/config và file pending ra bản lưu trong Spanish trước khi đối chiếu |

Để khôi phục DB:

1. Dừng watch bằng Ctrl+C, đóng các cửa sổ đang chạy tracker.
2. Đổi tên `data\tracker.db` thành `tracker-damaged.db` để giữ lại.
3. Chọn một bản `data\backups\tracker-YYYY-MM-DD.db`, **copy** thành `data\tracker.db`.
4. Chạy `.\run.cmd doctor`, rồi `state all` và `export`. Đối chiếu ngày backup với mức trong config; nếu có đổi mức sau backup thì chỉnh lại mức cho đúng.
5. Bản backup chụp trước lượt ingest đầu ngày có thể chưa có buổi mới. Chỉ khôi phục các dòng sau ngày backup từ archive vào inbox khi cần; giữ cả @date gốc, dòng đã có sẽ được bỏ qua.

Không xóa `data\inbox_archive` hoặc file lạ trong thư mục học. Những thư mục mức A1–C1 vốn có ở gốc được giữ nguyên; công cụ bổ sung cấu trúc `Grammar\A1`, `Writing\A1`… theo đặc tả.

## 8. Kiểm thử (không dùng dữ liệu học thật)

Trong môi trường đã cài thư viện:

```powershell
.\.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider --basetemp .test_tmp
```

Nếu không tạo `.venv`, thay bằng Python đang chạy được. Mọi DB test nằm trong thư mục tạm; fixture mẫu có đủ 11 thẻ và dòng sai ở `tests\fixtures\inbox_all.txt`. Không copy fixture vào inbox thật chỉ để thử.

Code chia theo sáu module trong `lang_tracker\modules`. Chỉ dẫn cho agent nằm trong `AGENTS.md`; đặc tả hiện hành và ghi chú triển khai cho AI nằm ở `docs\CODEX_SPEC_spanish_tracker.md` và `docs\implementation-plan.md` bằng tiếng Anh. Kết quả kiểm thử cho bạn đọc nằm ở `docs\verification.md`. Bản tiếng Việt trước khi chuyển đổi được giữ tại `docs\archive\pre-english` để đối chiếu.

