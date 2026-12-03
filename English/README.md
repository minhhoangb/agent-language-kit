# English Tracker – hướng dẫn từ đầu

Công cụ này lưu kết quả học trên máy bạn, không tự gọi AI và không cần mạng để chạy tracker. Với AI agent có quyền workspace, bạn chỉ trò chuyện và làm bài; agent đọc ngữ cảnh, chạy lệnh và lưu kết quả trong nền. SQLite ở data/english.db là dữ liệu chính. Excel chỉ để xem/lọc.

## Người học mới: để AI đánh giá trước khi bắt đầu

Hãy nhờ AI đánh giá năng lực tiếng Anh trước, rồi thống nhất mức khởi đầu và kế hoạch học. AI hỏi mục tiêu/kinh nghiệm, đưa từng bài ngắn và đánh giá riêng sáu kỹ năng; không suy cả sáu mức từ một bài viết. Các mức A1/A2 trong `config.yaml` chỉ là giá trị khởi tạo, chưa phải trình độ của bạn.

Kỹ năng thiếu bằng chứng được ghi là chưa đánh giá. Listening/Speaking là nhật ký tự báo cáo; không suy khả năng nghe hoặc phát âm từ câu trả lời bằng chữ. Mức AI đề xuất là ước lượng học tập. Với hồ sơ mới chưa có lịch sử, agent giải thích và chỉ đặt mức ban đầu khi bạn đồng ý; hồ sơ đã học phải giữ lịch sử và dùng quy trình xác nhận đổi mức.

Xem [quy trình bắt đầu chung](../README.md). Agent tự xử lý cấu hình đường dẫn, kiểm tra môi trường và lưu kết quả thật. Các hướng dẫn chạy lệnh/copy bên dưới dành cho thao tác kỹ thuật hoặc chat không có quyền workspace; bạn không phải làm chúng trong buổi học có agent quản lý. Ví dụ trong tài liệu không được nhập thành kết quả học.

## Ngôn ngữ theo người đọc

- **AI đọc tiếng Anh:** prompts/*.md, reference/error_codes.md, reference/rubrics/writing.md, mọi state.md và bản kế hoạch progress/plan-YYYY-Www-ai.md. Nội dung được viết gọn để giảm phần văn bản phải dán.
- **Bạn đọc tiếng Việt:** hướng dẫn này, trợ giúp/thông báo CLI, kết quả status/check-level, bản kế hoạch plan-YYYY-Www.md và báo cáo tháng. Dù prompt viết tiếng Anh, AI vẫn được yêu cầu giảng bài, giải thích và phản hồi cho bạn bằng tiếng Việt.
- **Dữ liệu học giữ nguyên:** bài tiếng Anh, nghĩa từ meaning_vi bằng tiếng Việt, mã lỗi, ngày, điểm và nội dung bạn đã nhập. ISSUE/ghi chú mới do AI tạo nên viết tiếng Anh; khi cập nhật ISSUE cũ, AI dùng mã ổn định trong state Writing; định dạng cũ vẫn yêu cầu giữ đúng mô tả để khớp.

Bạn không cần tự dịch prompt/state; chỉ copy và dán. Tên kỹ năng, mã lỗi và tên cột kỹ thuật vẫn giữ nguyên để chương trình nhận đúng định dạng.

## Khi nhờ Codex sửa dự án

Mở thư mục `D:\Language\English` làm project trong Codex. File [AGENTS.md](AGENTS.md) chứa hướng dẫn ngắn cho AI sửa code; [CODEX_SPEC_english_tracker.md](CODEX_SPEC_english_tracker.md) là đặc tả tiếng Anh đã cập nhật theo dự án hiện tại. Hai file này dành cho agent phát triển; bạn không cần dán chúng cho AI dạy tiếng Anh. Khi học, dùng gói context theo kỹ năng như hướng dẫn bên dưới; prompt/state riêng vẫn là nguồn để đối chiếu.

## Khởi chạy khi đang ở thư mục khác

Dùng đường dẫn đầy đủ tới `run.bat` của dự án English trong PowerShell; không cần chuyển thư mục trước:

```powershell
& "D:\Language\English\run.bat" --help
& "D:\Language\English\run.bat" state writing
```

Khi đã ở thư mục dự án, dùng `.\run.bat doctor`. Nếu chuyển dự án sang nơi khác, thay đường dẫn trong lệnh. `run.bat` dùng lại `tracker.cmd`, giữ cách tìm Python, tham số và mã thoát; launcher cũ vẫn hoạt động. Sao chép đầy đủ thư mục dự án, gồm package Python và các launcher, khi chuyển máy.

Nếu gõ `python tracker.py` ở nơi không có tracker.py, lỗi xuất hiện trước khi mã tracker chạy; thông báo đó thuộc Python và có thể vẫn là tiếng Anh. Dùng đường dẫn đầy đủ tới run.bat ở trên để tránh trường hợp này. Không đổi PATH hoặc cài lại Python chỉ để sửa lỗi thư mục. Khi tracker đã được nạp, thông báo thiếu cấu hình/gói chương trình được viết bằng tiếng Việt và có lệnh run.bat cụ thể.

Với `--config` trỏ sang bộ dữ liệu khác, dùng đường dẫn đầy đủ tới file cấu hình để việc đổi thư mục không đổi nơi tìm file.

## Một file context cho mỗi kỹ năng

Khi chat có quyền workspace, AI tự tạo/đọc context và lưu kết quả; bạn chỉ cần trò chuyện, làm bài và cung cấp dữ kiện tự báo cáo. Với chat không có quyền đọc file, tạo gói trước buổi học rồi chỉ dán nội dung một file:

```powershell
.\run.bat context writing
```

File tạo ra là `progress/context-writing.md`. Thay writing bằng grammar, vocabulary, reading, listening hoặc speaking để có file tương ứng. Mỗi lần tạo sẽ làm mới state đúng kỹ năng/cấp độ hiện tại và ghép prompt đang dùng, quy tắc chung, bảng mã, rubric Writing bắt buộc nếu cần, cấu hình kỹ năng và ngày/múi giờ. Các tài liệu đã nhúng nguyên bản không bị chèn thêm lần nữa. Không cần dán thêm prompt/state/rubric riêng.

Gói mang theo checkpoint đang chờ của đúng kỹ năng và bài dài được lưu qua task_path; không trộn buổi khác hoặc chép lại buổi đã saved. Tài liệu bắt buộc thiếu/rỗng, checkpoint mơ hồ hay đường dẫn ngoài dự án sẽ báo lỗi và giữ gói cũ. File riêng của bạn trùng tên không bị ghi đè. Gói không tự nhập inbox, chấm bài hoặc đổi mức. Tạo lại trước buổi mới để ngày/state không cũ; khi người học chỉ định ngày khác thì dùng @date đúng ngày buổi học.

## 1. Chuẩn bị lần đầu

Trên máy này đã có Python và thư viện, chương trình ở `D:\Language\English`. Bạn có thể dùng ngay bước 2.

Nếu chuyển sang máy Windows 10/11 mới:

1. Cài Python 3.10 trở lên từ trang chính thức python.org. Trong trình cài đặt chọn thêm Python vào PATH nếu có lựa chọn đó.
2. Sao chép toàn bộ thư mục English, gồm english_tracker và requirements.txt.
3. Mở thư mục English bằng File Explorer, bấm thanh địa chỉ, gõ `powershell`, Enter. Cửa sổ lệnh sẽ mở tại đây.
4. Gõ từng dòng, nhấn Enter sau mỗi dòng:

```powershell
python --version
python -m pip install -r requirements.txt
python tracker.py init
python tracker.py doctor
```

Cài thư viện cần mạng lần đầu; dùng hàng ngày không cần mạng. Nếu `python` không chạy, thử `py -3` thay `python` ở mọi lệnh. Riêng máy này Python thực nằm ở:

```powershell
& "$env:USERPROFILE\AppData\Local\Python\pythoncore-3.14-64\python.exe" tracker.py doctor
```

Bạn cũng có thể dùng `tracker.cmd` cho các lệnh (tự tìm Python):

```powershell
.\tracker.cmd doctor
.\tracker.cmd state writing
```

Nếu chuyển vị trí, sửa `root` trong config.yaml thành thư mục English mới, giữ dấu nháy và dùng dấu `/`, ví dụ `root: "E:/English"`. Không sửa root khi chỉ muốn đổi mức; hãy dùng promote/demote. Lệnh init giữ nguyên file có sẵn và tạo đủ 30 thư mục kỹ năng/mức còn thiếu.

## 2. Một buổi Writing từ đầu đến cuối

1. Mở PowerShell tại thư mục English. Tạo gói cho buổi học:

```powershell
.\run.bat context writing
```

2. Trong chế độ dán file dự phòng, dán duy nhất `progress/context-writing.md` vào chat. Gói đã có state, prompt/common rules, bảng mã và rubric `reference/rubrics/writing.md` bắt buộc trước chấm điểm; bảng tóm tắt trong prompt không thay thế rubric đầy đủ. Khi có workspace, AI tự đọc gói. Nếu chưa đọc được rubric thì chỉ luyện bài, chưa chấm điểm. Lần đầu state trống là bình thường. Không dán database hoặc Excel. Cách ghép các file riêng vẫn dùng được nếu cần đối chiếu.
3. Nói thời gian bạn có, ví dụ “Tôi có 20 phút”. Làm bài và sửa theo hướng dẫn AI.
4. Cuối buổi AI trả một khối các dòng kết quả. Chỉ copy phần bên trong khối code, dán cuối file inbox.txt bằng Notepad, lưu UTF-8 (Ctrl+S). Ví dụ dưới chỉ minh họa; dùng dữ liệu buổi thật:

```text
@date YYYY-MM-DD
ERR | grammar | G-SVA | he go | he goes | He go home. | 1 | writing
WRITE | 100 | 6 | 20 | grammar=2,vocabulary=3,naturalness=2,clarity=3,logic=2,cohesion=2 | logic | better | còn thiếu lý do
ISSUE | logic | thiếu lý do hỗ trợ ý chính | open
```

5. Chạy:

```powershell
python tracker.py ingest
python tracker.py status
python tracker.py state writing
```

6. Xem số dòng đã thêm/lỗi/trùng. Dòng thành công được lưu DB, lưu archive rồi mới bỏ khỏi inbox. Dòng lỗi còn trong inbox để sửa; lý do ở data/inbox_errors.txt. Tạo lại gói context trước khi bắt đầu buổi tiếp theo. Có thể mở Writing/A2/tracking.xlsx để lọc dữ liệu.

Thay writing bằng grammar, vocabulary, reading, listening hoặc speaking để dùng kỹ năng khác, với prompt tương ứng. Listening và Speaking chỉ tự ghi nhật ký, script không nghe/nhận dạng giọng nói hay tự chấm.

## 3. Các lệnh thường dùng

Đặt tên kỹ năng bằng chữ thường: grammar, vocabulary, reading, writing, listening, speaking.

| Lệnh | Khi dùng |
|---|---|
| `python tracker.py init` | Tạo cấu trúc/file còn thiếu, không ghi đè file đã có |
| `python tracker.py doctor` | Kiểm tra cấu hình, DB, thư viện, thư mục/quyền ghi |
| `python tracker.py ingest` | Sau khi dán và lưu inbox |
| `python tracker.py watch` | Để cửa sổ mở, tự nhập sau khi file im lặng 3 giây; Ctrl+C để dừng |
| `python tracker.py status` | Xem mức, streak, lỗi tồn đọng, từ đến hạn |
| `python tracker.py state vocabulary` | Sinh/in state của kỹ năng, ở mức hiện tại |
| `.\run.bat context writing` | Tạo một file context Writing; thay bằng kỹ năng cần dùng |
| `python tracker.py state all` | Sinh cả 6 state, mỗi file dưới 350 từ |
| `python tracker.py plan` | Tạo kế hoạch tiếng Việt cho bạn và bản đuôi -ai.md tiếng Anh để dán cho AI; Chủ nhật lập tuần tiếp |
| `python tracker.py report 2026-11` | Báo cáo tháng so tháng trước |
| `python tracker.py report 2026-11 --level A2` | Báo cáo chỉ các bản ghi ở A2 |
| `python tracker.py check-level reading` | Xem từng điều kiện, chưa đổi mức |
| `python tracker.py promote reading --test-passed` | Sau khi qua kiểm tra, nhập y để lên một mức; n để hủy |
| `python tracker.py demote reading` | Thấy quá sức: nhập y để hạ một mức |
| `python tracker.py export` | Xuất lại Excel cho mọi mức có dữ liệu |
| `python tracker.py backup` | Sao lưu SQLite, giữ 14 bản theo ngày |
| `python tracker.py ingest --help` | Xem trợ giúp của một lệnh |

Tệp sinh ra: state tiếng Anh trong `{Kỹ năng}/{Mức}/state.md`; Excel trong từng mức đã có dữ liệu; kế hoạch/báo cáo/lịch sử mức trong progress. Đọc `plan-YYYY-Www.md` bằng tiếng Việt. Bản `plan-YYYY-Www-ai.md` là tài liệu tùy chọn khi cần trao đổi riêng về kế hoạch tuần; không cần dán thêm vào mỗi buổi học dùng gói context. Các file bạn tự thêm được giữ nguyên. Các file do chương trình sinh (state, Excel, cả hai bản kế hoạch cùng tuần, báo cáo cùng tháng) được thay bằng bản mới khi chạy lệnh tương ứng.

Muốn dùng cấu hình khác, đặt `--config` trước tên lệnh:

```powershell
python tracker.py --config "E:/English/config.yaml" status
python tracker.py init --root "E:/English"
```

Lệnh init với root khác chỉ tạo dữ liệu/tài liệu, không sao chép chương trình. Để dùng trên máy khác cần sao chép cả package và tracker.py.

## 4. Cách điền inbox

Mỗi dòng một bản ghi, trường cách nhau bằng ` | `. Không dùng `|` trong nội dung, thay bằng `/`. Dòng trống hoặc bắt đầu `#` được bỏ qua. Không dán dấu ba backtick của khối code. Mỗi khối inbox của một buổi phải mở đầu bằng `@date YYYY-MM-DD` với ngày học thực tế. Buổi hôm nay dùng ngày địa phương theo cấu hình, trừ khi bạn chỉ định ngày khác; không lấy ngày cũ trong state làm hôm nay. Để tương thích dữ liệu cũ, thiếu @date vẫn được nhập theo ngày mặc định nhưng ingest in cảnh báo tiếng Việt, nêu rõ ngày đang dùng. Khi phục hồi lượt nhập bị gián đoạn, bản ghi đã lưu giữ ngày gốc và không nhập trùng. Muốn nhập buổi cũ, đặt ngày của buổi đó trước các dòng tương ứng. Ngày giữ hiệu lực đến chỉ thị tiếp theo; nếu còn dòng lỗi từ buổi cũ, thêm @date ngày hôm nay trước khi dán buổi mới. Script chỉ giữ các chỉ thị ngày còn cần cho dòng lỗi; nhóm đã nhập hết được dọn cả @date để không áp ngày cũ cho buổi mới; buổi mới vẫn phải có @date riêng.

Các thẻ (trường cuối tùy chọn có thể bỏ; trường giữa trống vẫn giữ dấu phân cách):

```text
@date YYYY-MM-DD
ERR | area | code | wrong | correct | sentence | severity | source
PASS | code_or_wrong | source
WRITE | words | sentences | minutes | scores | focus | verdict | level_note
ISSUE | dimension | text | status
ISSUE | W-017 | resolved
VOCAB | word | pos | meaning_vi | example | word_level | origin
VTEST | word | mode | result
READ | title | level | words | minutes | main=2/2,detail=1/2,infer=0/1,context=1/1 | unknown_words
EXERCISE | module | code_or_topic | correct | total
LISTEN | source | minutes | level | main_pct | detail_pct | verbatim_pct | subtitle | note
SPEAK | topic | minutes | fluency | pronunciation | vocabulary | note
TEST | skill | level | result | note
```

ERR area: grammar, vocab, collocation, preposition, spelling, punctuation, cohesion, style; severity=1/2; source=writing mặc định, hoặc exercise. PASS source mặc định exercise, mục phải đã có ERR. WRITE scores dạng `grammar=3,logic=2`, chỉ chấm chiều có bằng chứng; focus là một chiều; verdict better/same/worse. ISSUE open/resolved. VOCAB mức A1–C1, origin mặc định other. VTEST mode recognize/use, result pass/fail. READ từ lạ cách nhau dấu phẩy; không tự thêm kho từ. LISTEN subtitle none/en/vi, phần trăm 0–100. SPEAK điểm nguyên 1–4. TEST pass/fail.

Dòng trùng có cùng ngày và nội dung đã chuẩn hóa khoảng trắng quanh dấu phân cách sẽ được bỏ qua. Nếu cùng ngày bạn thực sự lặp bài với kết quả y hệt, hãy thêm ghi chú khác ở trường note/sentence nơi có hỗ trợ để phân biệt. Không xuất PASS và EXERCISE cho cùng một lần làm đúng để tránh tính hai lượt. Dữ liệu sai nội dung nhưng đúng format đã vào DB thì không thể sửa bằng dán lại; hãy backup và nhờ người hỗ trợ điều chỉnh, đừng tự sửa SQLite.

## 5. Điều chỉnh và quy ước

Reading là HAI chat mỗi tuần theo cấu hình hiện tại (`reading.weekly_texts: 2`). Đọc hằng ngày là tự đọc, không tính thêm chat. Phút Reading trong bảng phân bổ hằng ngày là thời gian tự đọc, không phải số chat. Chỉ ghi READ khi có bài đọc và câu trả lời thực tế được chấm; không tạo kết quả hoàn thành cho việc tự đọc chưa được đánh giá.

Giới hạn state Vocabulary: tối đa 5 từ ôn và 5 từ hay quên; cấu hình ít hơn vẫn được giữ, giá trị cũ 15 hoặc lớn hơn được hạ xuống 5 kèm cảnh báo. Chỉ rút phần hiển thị từ/nghĩa; không xóa từ, đổi lịch ôn hoặc giảm số đếm đến hạn. Nội dung đầy đủ còn trong DB, không dùng từ bị cắt làm khóa VTEST. Kích thước không tăng theo toàn bộ lịch sử, nhưng vẫn có thể dao động vì nội dung và số chữ số trong thống kê.

Mỗi kỹ năng có mức riêng trong config.yaml; mọi ngưỡng nghiệp vụ, hệ số và khoảng ôn đều ở đây. Thiếu/sai khóa an toàn sẽ có cảnh báo và dùng mặc định. Đường dẫn root sai thì dừng để tránh ghi nhầm. Không dùng tab để thụt đầu dòng YAML. `week_starts_on` nhận monday hoặc sunday.

Grammar: chỉ các pass sau lần sai cuối được dùng xét FIXED, cách nhau ít nhất 7 ngày mặc định. Lỗi cũ được mang sang mức mới. PRACTICING chỉ có hiệu lực trong tuần đã chọn. Điều kiện nhiều tuần dùng từng tuần đã kết thúc, không lấy số liệu hiện tại suy ngược quá khứ.

Mỗi ISSUE Writing có mã ổn định như `W-017` trong state, riêng cho từng dự án ngôn ngữ. Đóng bằng `ISSUE | W-017 | resolved`, ghi nhận lại/mở lại bằng `ISSUE | W-017 | open`; lấy mã có sẵn, không tự đặt mã. Vấn đề mới vẫn dùng `ISSUE | dimension | text | open`; định dạng cũ được giữ tương thích. Schema 1 tự chuyển sang 2 khi mở DB, cấp mã cho vấn đề cũ, giữ nguyên lịch sử và biên nhận; làm mới state hoặc nhập lùi ngày không đổi mã.

Writing: ERR source=writing được nối WRITE theo ngày và mức Writing lúc nhập; nhiều WRITE cùng ngày chia số lỗi theo số từ. Vì format ISSUE không có mã buổi, vấn đề lặp được xác nhận trên các ngày buổi học khác nhau. Chiều ổn được loại khỏi các gợi ý chiều, nhưng một lỗi cũ cụ thể vẫn được nhắc. Streak còn hiệu lực nếu hôm nay chưa viết nhưng hôm qua có viết.

Vocabulary: ngăn recognize/use tách riêng; pass lên một ngăn, fail về 1. ERR vocab/collocation có correct khớp từ thì đưa use về 1, đến hạn ngay. Lịch sử ôn lưu riêng; nhập lại VOCAB cập nhật mô tả nhưng giữ lịch ôn. Báo cáo nhớ sau 7/30 ngày dùng các lượt có khoảng cách từ lần ôn cùng mode trước đó ≥7/30 ngày, hiển thị số mẫu; không có mẫu không ghi 0%. Từ quá mức được giữ trong kho nhưng chưa chọn ôn. Mức bản ghi là mức kỹ năng khi nhập; mức nguồn đọc/nghe/từ có cột riêng.

check-level chỉ gợi ý đủ điều kiện làm bài kiểm tra. promote cần cờ và y/n, không tự kiểm tra bạn hay tự lên cấp; bạn có thể xác nhận đã vượt bài kiểm tra thực tế dù nhật ký còn thiếu mẫu. C1 là mức tối đa. demote cần y/n, không cần cờ đã đỗ.

## 6. Lỗi thường gặp và phục hồi

- **Không tìm thấy Python hoặc mở Microsoft Store:** dùng `py -3`, `tracker.cmd` hoặc đường dẫn Python thực ở phần 1. Tắt bí danh Python của Microsoft Store nếu muốn dùng `python` trong Terminal.
- **Thiếu thư viện:** chạy `python -m pip install -r requirements.txt` bằng cùng Python đang chạy tracker. Nếu máy không có mạng, cần chuẩn bị các gói cài đặt trước.
- **Config sai:** xem tên khóa trong cảnh báo. Sửa YAML trong Notepad; có thể đối chiếu mặc định ở english_tracker/config.py. Chạy doctor sau sửa.
- **Excel đang mở:** DB vẫn đã lưu. Đóng tracking.xlsx, chạy `python tracker.py export`. Không nhập sửa từ Excel ngược vào tracker.
- **Inbox có dòng lỗi:** sửa ngay dòng còn lại, xem data/inbox_errors.txt; chạy ingest lại. File này là danh sách lỗi lần gần nhất, không là lịch sử; archive và DB giữ lịch sử thành công.
- **Mất điện/lỗi ghi archive:** giữ inbox và chạy lại. Sổ nhận trong DB chống trùng; archive thành công trước khi dọn inbox. Nếu file đang được sửa trong lúc nhập, tracker giữ nguyên inbox và nhắc chạy lại.
- **Đổi cấp bị gián đoạn:** ý định đổi cấp được lưu cùng lịch sử trong DB. Lệnh tiếp theo tự hoàn tất config/state; không bấm lên cấp lần nữa trước khi kiểm tra status.
- **DB hỏng:** dừng watch/đóng tracker. Không xóa english.db. Đổi tên file lỗi thành english-damaged.db để giữ lại. Chọn bản data/backups/english-YYYY-MM-DD.db gần nhất, copy (không di chuyển) về data/english.db. Chạy doctor. Backup tự tạo trước lần ingest đầu ngày, nên dùng archive sau thời điểm backup để khôi phục các buổi còn thiếu; dòng trùng sẽ tự bỏ qua. Sao chép archive sang inbox để nhập lại, không sửa bản archive gốc.
- **Quyền ghi/ổ đĩa đầy:** giải phóng dung lượng hoặc sửa quyền thư mục; giữ inbox, chạy lại. Tệp tạm chưa đổi tên không thay thế dữ liệu chính.

Nên sao chép cả thư mục English sang ổ khác định kỳ để bảo vệ cả DB, cấu hình, thẻ bài học và ghi chú. Backup tự động chỉ bảo vệ SQLite, không thay thế bản sao toàn thư mục.

## 7. Chạy kiểm thử (không bắt buộc khi dùng hàng ngày)

```powershell
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

Tests dùng thư mục tạm, không ghi vào dữ liệu học thật. Fixture tests/fixtures/all_tags.txt gồm dữ liệu mẫu và dòng sai có chủ đích; không nhập nó vào DB học thật. Chi tiết quyết định triển khai nằm ở docs/implementation-plan.md.

