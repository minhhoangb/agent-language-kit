# Language — workspace học ngoại ngữ cho AI agent

## Bắt đầu bằng đánh giá năng lực, rồi mới lập kế hoạch học

**Với người học mới, hãy để AI đánh giá năng lực từng kỹ năng trước.** Các mức A1/A2 đang có trong cấu hình chỉ là giá trị khởi tạo, không phải kết quả đánh giá của bạn. Bản chia sẻ không kèm lịch sử học hoặc kết quả chạy thử.

Đây là bộ công cụ để AI agent làm gia sư và quản lý tiến độ. Bạn trò chuyện, làm bài và cung cấp thông tin tự báo cáo; agent đọc hướng dẫn, chạy tracker và lưu kết quả trong nền. Tracker không tự gọi AI/API. Cần dùng một AI agent có quyền đọc/ghi file và chạy lệnh để có quy trình này.

1. **Mở đúng dự án ngôn ngữ:** `English/`, `Germany/` (tiếng Đức) hoặc `Spanish/`. Giữ cả thư mục gốc với `AGENTS.md`; agent chỉ thao tác trong dự án ngôn ngữ đã mở.
2. **Nhờ AI đánh giá đầu vào:** AI hỏi mục tiêu, kinh nghiệm và thời gian học, rồi đưa từng bài ngắn để thu thập bằng chứng. Có thể chia việc đánh giá qua nhiều buổi.
3. **Đánh giá riêng sáu kỹ năng:** Grammar, Vocabulary, Reading, Writing, Listening và Speaking có mức riêng. Không suy mức cả sáu từ một bài viết. Chưa đủ bằng chứng thì ghi rõ chưa đánh giá; mức AI đề xuất là ước lượng học tập, không phải chứng chỉ CEFR. Listening/Speaking trong tracker là nhật ký tự báo cáo; không suy khả năng nghe hoặc phát âm từ văn bản.
4. **Thống nhất mức khởi đầu và ưu tiên:** với hồ sơ mới chưa có lịch sử, agent giải thích đề xuất và chỉ đặt mức ban đầu sau khi bạn đồng ý. Nếu đã có lịch sử, giữ nguyên dữ liệu; đổi mức phải theo quy trình xác nhận của tracker. Lên cấp vẫn cần bài kiểm tra đạt và xác nhận.
5. **Bắt đầu học và lưu kết quả thật:** agent chọn bài theo mức, lỗi và nhu cầu thực tế; sửa bài, nhập kết quả bằng tracker, kiểm tra việc lưu rồi tóm tắt bằng tiếng Việt. Không nhập ví dụ trong README hoặc dữ liệu test thành thành tích học.

Bạn có thể bắt đầu bằng: “Hãy đánh giá trình độ hiện tại của tôi theo từng kỹ năng trước, rồi cùng tôi chọn mức khởi đầu và cách học phù hợp.” Bạn không cần tự mở inbox, dán kết quả hoặc chạy lệnh khi agent đã có quyền workspace.

## Chuẩn bị cho agent

- Đọc `AGENTS.md` ở gốc và trong dự án ngôn ngữ; dùng đúng prompt, rubric và mã lỗi của dự án đó.
- Kiểm tra Python 3.10+ và các thư viện trong `requirements.txt`. Chỉ cài phần còn thiếu; không cài lại môi trường đang hoạt động.
- Khi chuyển máy hoặc đường dẫn, cập nhật `root` trong `config.yaml` đúng thư mục ngôn ngữ trước khi chạy tracker. Không dùng đường dẫn máy cũ hoặc trỏ sang ngôn ngữ khác.
- Với bản mới chưa có dữ liệu, chạy `run.bat init` và `run.bat doctor` từ thư mục ngôn ngữ để tạo thành phần còn thiếu. `init` giữ file có sẵn; không dùng nó để xóa lịch sử hay làm lại hồ sơ đang học.
- Không tạo buổi học hoàn thành, điểm số hoặc checkpoint giả trong lúc chuẩn bị môi trường. Bài đánh giá chưa trả lời không được chấm.

## Các tracker hiện có

| Thư mục | Ngôn ngữ | Hướng dẫn chi tiết |
|---|---|---|
| `English/` | Tiếng Anh | [README English](English/README.md) |
| `Germany/` | Tiếng Đức | [README Germany](Germany/README.md) |
| `Spanish/` | Tiếng Tây Ban Nha | [README Spanish](Spanish/README.md) |

Mỗi tracker độc lập, có cấu hình, mã lỗi và dữ liệu riêng. Các bước chạy lệnh/copy trong README chi tiết là hướng dẫn kỹ thuật hoặc phương án dự phòng khi chat không có quyền workspace.

## Chia sẻ mã nguồn và giữ dữ liệu riêng

SQLite là dữ liệu gốc; Excel chỉ là bản xuất. `.gitignore` loại dữ liệu runtime, inbox, state, context, kế hoạch/báo cáo cá nhân, file Excel, cache và thư mục kiểm thử tạm khỏi bản mã nguồn. Các mức trong cấu hình vẫn cần được xem lại khi tiếp nhận người học mới.

Dữ liệu học phát sinh sau này cần được sao lưu riêng, tốt nhất có thêm một bản ngoài máy. Push mã nguồn không sao lưu những file đã bị loại trừ. Giữ bộ kiểm thử trong `tests/`; dữ liệu do kiểm thử sinh ra không phải dữ liệu học.
