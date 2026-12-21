# V7.6: Lưu chỉ số tập trung, xác nhận hoàn thành rồi chuyển đề

Mặc định tắt; chức năng cũ không thay đổi. Dùng PostgreSQL do trường/GV quản lý, không dùng SQLite/GitHub lưu dữ liệu HS. Không gửi nội dung hội thoại, đề, ảnh, họ tên, IP hay thiết bị vào bảng mới. Mã HS vẫn là mã giả danh, phải được bảo vệ. Chỉ số không phải điểm năng lực hay bằng chứng tác động.

## Chuẩn bị của quản trị viên
1. Duyệt đường kết nối từ máy chủ Streamlit, TLS xác thực hostname và CA, không mở DB ra Internet một cách tùy tiện. Nếu DB chỉ ở nội bộ, triển khai ứng dụng trong mạng tin cậy hoặc phương án kết nối do IT phê duyệt. Không gửi DSN/mật khẩu trong chat, issue hoặc GitHub.
2. Sao lưu, tạo DB/role dành riêng, chạy `sql/v76_research_sync.sql` bằng DBA. Cấp quyền CONNECT, USAGE, SELECT/INSERT tối thiểu như cuối file. Cấu hình bản sao lưu, thời hạn lưu, quản trị quyền, quy trình xóa theo yêu cầu. Không cấp quyền sửa/xóa cho app.
3. Trong Streamlit Secrets (chỉ quản trị viên), cấu hình mẫu -- thay toàn bộ giá trị giả, không commit:

```toml
RESEARCH_SYNC_ENABLED = "true"
RESEARCH_SYNC_BATCH = "PILOT-TECH"
RESEARCH_SYNC_KIND = "synthetic"
RESEARCH_SYNC_N = "3"
RESEARCH_SYNC_DSN = "host=DB_HOST dbname=DB_NAME user=DB_ROLE password=DB_PASSWORD sslmode=verify-full sslrootcert=/approved/ca.pem"
RESEARCH_SYNC_TOKEN_SECRET = "REPLACE_WITH_RANDOM_SECRET_AT_LEAST_32_CHARACTERS"
RESEARCH_SYNC_STUDY_APPROVED = "false"
```

Trên Streamlit Community Cloud, nếu không có đường dẫn chứng chỉ riêng, tải CA chính thức từ Supabase Dashboard > Database > Settings > SSL Configuration. Thêm vào Secrets:
 
```toml
RESEARCH_SYNC_CA_PEM = """
-----BEGIN CERTIFICATE-----
NỘI DUNG CHỨNG CHỈ CA THỰC TẾ TẢI TỪ SUPABASE
-----END CERTIFICATE-----
"""
```

Khi dùng CA PEM, bỏ tham số `sslrootcert=/approved/ca.pem` trong DSN; vẫn giữ `sslmode=verify-full`. Chọn Session pooler từ Connect của project (port và host do dashboard cung cấp); dùng tên role riêng kèm project ref theo hướng dẫn Supabase, không dùng role quản trị. File CA tạm được xóa ngay sau xác thực TLS. Đường dẫn chứng chỉ tùy môi trường máy chủ ứng dụng. Khóa truy cập phải là chuỗi ngẫu nhiên mạnh, riêng cho đợt. Dùng ADMIN_PASSWORD mạnh đã có. Kiểm tra không lộ DSN trong logs; không xuất danh sách mã truy cập chung cho HS.

## Kiểm tra kỹ thuật
Góc giáo viên > KHKT: minh chứng ẩn danh > Thống kê máy chủ > Cấp mã truy cập riêng. Dùng mã giả, nhận mã tương ứng, chọn Đề 1, đồng ý thu thập chỉ số. Giải bài; kiểm tra mỗi lượt báo đã lưu. Khi gia sư xác nhận hoàn thành, bấm Chuyển bài tiếp theo; đề cũ ghi vào DB, giữ mã HS, nhập đề 2 mới. Sau đề 2, làm mới thống kê GV: 1 HS có dữ liệu, 2 bài hoàn thành, 1 HS hoàn thành hai đề (nếu thực sự hoàn thành). Thử ngắt kết nối DB: không báo đã lưu; giữ hàng đợi trong phiên, bấm thử lại. Tải tệp chỉ số chờ lưu có chữ ký trước khi đóng trang; GV có thể khôi phục trong cùng đợt. Dữ liệu đang chờ trong phiên không tự tồn tại qua restart nếu chưa tải tệp. Bản ghi đã commit tồn tại qua restart và retry không trùng.

Mỗi HS nhập đúng mã đề được giao; đề bài vẫn do GV cấp theo protocol đã chốt. Bảng không tự xác minh HS đã nhập đúng văn bản đề được giao; GV đối chiếu khi cần. Lượt bỏ dở không tính hoàn thành. Nếu nhiều phiên HS–đề, giữ chi tiết, đếm cặp hoàn thành duy nhất và cảnh báo; giáo viên quyết định lựa chọn theo protocol. Không tự tính điểm rubric.

## Triển khai thật sau kiểm tra
Chỉ sau khi nhà trường phê duyệt, đồng ý phù hợp của HS/phụ huynh và kiểm tra kết nối thực tế: đợt mới, KIND=study, N=40, batch riêng, khóa truy cập riêng, STUDY_APPROVED=true. Cho 1 HS rồi 3 HS thử nghiệm trước khi mở rộng; theo dõi 40 HS × hai đề = 80 cặp dự kiến. Không nhập dữ liệu giả vào đợt study. Không nhầm các chỉ số kỹ thuật với kết quả nghiên cứu. Trước mỗi đợt, kiểm tra sao lưu và xuất CSV; tắt RESEARCH_SYNC_ENABLED khi đợt kết thúc.
