# V7.4 — Đồng bộ giao diện Mẫu 1

Nền nghiệm thu: V7.3, commit `eaae0283`; nhánh hoàn nguyên:
`backup/main-v73-before-v74-20261220`.

## Phạm vi nâng cấp

- V7.4.1: hệ màu, kiểu chữ, tiêu đề, thẻ, trạng thái và bố cục thống nhất với trang chủ Mẫu 1; giữ nguyên trang chủ đã duyệt.
- V7.4.2: gia sư hai khu vực đề/hình và hội thoại; hiển thị T1–T3 theo trạng thái sư phạm có sẵn, không tự chuyển giai đoạn; liên kết chuyển nhanh.
- V7.4.3: kho học liệu với số bài và bài tập lấy từ dữ liệu hiện hữu; nhật ký với nút tiếp tục; không đổi dữ liệu xuất.
- V7.4.4: góc giáo viên, quản lý đợt và biểu đồ rubric mô tả cùng tập cặp đủ điểm; không thay đổi xác thực, tính điểm, cấu trúc CSV hay điều kiện chấp thuận.
- V7.4.5: hướng dẫn phân nhóm, điều chỉnh bố cục điện thoại, kiểm tra 1440/1024/390/360 px, cỡ nút và thứ tự đề–hình trước hội thoại.
- V7.4.6: kiểm thử hồi quy Python/JS, AppTest và trình duyệt với dữ liệu giả lập; lưu minh chứng từ CI. Không đưa dữ liệu giả lập vào kết quả nghiên cứu.

## Điều kiện triển khai

Chỉ hợp nhất PR khi toàn bộ kiểm định thành công. Bộ điều khiển, Gia sư,
Geometry Constraint Engine và các mô-đun tính điểm/CSV không đổi; thay đổi kiểm thử
cũ chỉ cập nhật kiểm tra tiêu đề trình bày. Không gửi nội dung tới Gemini hay
GeoGebra trong kiểm định offline; hình dự phòng được kiểm tra trực tiếp,
các tích hợp bên ngoài vẫn yêu cầu điều kiện bật như trước.

Mã triển khai được đọc từ commit thực tế; `DOT01` nếu đã bắt đầu thu thập
dữ liệu cần giữ mã phiên bản và bộ đề/rubric đã chốt. Không lấy kết quả giả
lập làm minh chứng tác động nhân quả.
