# V5.5 — Bộ điều khiển sư phạm dùng chung Chương V

Đây là mô-đun kỹ thuật hỗ trợ gia sư gợi mở, **không** phải bộ chấm tự động mọi bài Toán 9.

## Quy trình thống nhất

1. Phân loại dạng toán trong phạm vi bài học đã chọn/tự nhận diện (B13–B17).
2. Kiểm tra các phép tính số học được viết rõ bằng số; khi sai, yêu cầu học sinh sửa trước.
3. Dùng bộ kiểm chứng chuyên biệt **nếu có đủ dữ kiện**. Không khẳng định mọi lập luận đều đúng chỉ vì có đáp số.
4. Chọn một câu hỏi tiếp theo theo dạng toán, bằng chứng HS đã viết và mức độ gợi mở.
5. Dùng Gemini để diễn đạt thích ứng, nhưng chặn các phản hồi lạc đề rõ rệt.
6. Khi API lỗi/phản hồi bị từ chối, dùng cùng chính sách câu hỏi cho chế độ dự phòng.
7. Chỉ xác nhận hoàn thành khi có đủ căn cứ do bộ kiểm chứng hỗ trợ; còn thiếu thì tiếp tục gợi mở.

## Giới hạn cần tiếp tục kiểm chứng

- Bộ kiểm tra số học chỉ xử lý phép bằng số đơn giản; không phải CAS hay công cụ chứng minh hình học.
- Bộ phân loại chỉ bao phủ một số dạng tiêu biểu, chưa đủ chứng minh bao phủ mọi bài.
- Phát hiện hỏi lặp là theo độ giống câu chữ, không thể bảo đảm hiểu trọn vẹn ý nghĩa.
- V5.5 ưu tiên duy trì cơ chế kiểm chứng đã hoạt động tốt của B13/B14/B17.
- Cần thử trên bản Streamlit tách biệt với Gemini thật và bộ đề do giáo viên thẩm định trước khi triển khai chính thức.
