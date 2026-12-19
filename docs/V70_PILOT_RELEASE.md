# V7.0 – ứng viên phục vụ thực nghiệm

Nền phục hồi: f0afe1a6d8f72d4d4620b0cd23349e4cc10ca3e4. Không thay đổi mô-đun Geometry Constraint Engine hay bộ gia sư T1–T3.

- CSV sự kiện v2 ghi mã triển khai từng lượt. V1 được nhập với revision=unknown, không gán hồi tố. Cảnh báo khi gộp nhiều phiên bản hoặc phiên thiếu mã. Mã HS là mã giả danh, không phải bảo đảm ẩn danh tuyệt đối.
- Rubric giáo viên 0–3, năm tiêu chí; tổng điểm trung bình tính trực tiếp trên cặp đầy đủ, cảnh báo cùng mẫu đề. Không suy diễn nhân quả từ trước–sau đơn nhóm.
- Tệp JSON khôi phục có lời chat, chỉ lưu riêng, không dùng làm CSV nghiên cứu. Khôi phục không bật lại quyền API, ghi nghiên cứu, đồng bộ GitHub. Phiên nghiên cứu không đồng bộ telemetry GitHub và không cho lưu lời chat vào SQLite qua chức năng cũ của gia sư.
- Giáo viên giữ mật khẩu riêng; không nhập thông tin định danh vào AI hoặc nhật ký. Kiểm tra cấu hình thật (không đưa secrets vào GitHub), quy trình thông tin và đồng thuận của nhà trường/phụ huynh/học sinh trước thực nghiệm. Mã phiên bản cần nhất quán trong mỗi đợt; đóng băng sau nghiệm thu, không tự thay trong thời gian thu dữ liệu.

Cổng nghiệm thu: CI hồi quy + kiểm thử pilot tổng hợp; sau đó nghiệm thu giao diện với mã giả, một lần xuất CSV và nhập trong Góc giáo viên. Chưa xác nhận toàn bộ bài SGK hoặc hiệu quả học tập. Không có dữ liệu thực nghiệm được tạo tự động.
