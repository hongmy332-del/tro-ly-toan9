# V5.7 – Hình vẽ hỗ trợ bên cạnh hội thoại (thử nghiệm)

**Sản phẩm:** TRỢ LÝ GỢI MỞ TOÁN 9.

**Mục tiêu:** Giúp học sinh quan sát cấu trúc hình học, tự dựng hình từng bước, nhận xét ảnh học sinh vẽ, nhưng không giải thay hoặc suy ra kết luận hình học chỉ từ tỷ lệ hình.

**Phạm vi bảo đảm:** Bản dựng xác định cho đề liên bài Bài 14 + Bài 16 về dây PQ, trung điểm I, tiếp tuyến tại P cắt OI ở M. Mẫu minh họa dây AB và tiếp tuyến tại A chỉ hiển thị khi giả thiết nêu rõ. Đề khác chưa khớp mẫu sẽ nhận thông báo, không dựng hình tưởng tượng.

**Giao diện:** Đề bài nằm phía trên hình vẽ ở cột bên trái, hội thoại gia sư ở cột bên phải. Trên điện thoại, đề và hình xuất hiện trước cuộc trao đổi. Có hai chế độ "Xem hình theo đề" và "Tập tự vẽ từng bước"; có hướng dẫn dựng hình, tùy chọn đường phụ OP, OQ. MQ là đường cần chứng minh, được vẽ nét đứt; không tự đánh dấu OQ vuông góc MQ.

**Ảnh tự vẽ:** Chỉ gửi đến Google Gemini khi học sinh tải/chụp ảnh và đồng ý. Học sinh phải che thông tin riêng tư. Gemini chỉ mô tả nhãn, các nét quan sát được, phần có thể thiếu/sai và bất định. Phản hồi không được dùng như chứng nhận hình đúng hoặc lời giải đúng. Không gửi dữ liệu ảnh vào GitHub.

**Giới hạn:** Chưa tạo chính xác mọi loại hình từ đề tự nhập. Chưa thể chấm đúng/sai hình vẽ. Các nội dung tham khảo dựa trên bản mẫu SGK KNTT; chưa đối chiếu đầy đủ bản in 2026.

**Thử nghiệm:** Kiểm thử hình trong tests/test_geometry_diagram_v57.py và giới hạn nhận xét ảnh trong tests/test_student_diagram_review_v57.py; CI chạy kiểm thử hồi quy và khởi động Streamlit. Nhánh ổn định khkt-v5.3-supham không thay đổi.


Mở rộng thí điểm theo số liệu: Bài 13 khi R và OM rõ ràng; Bài 15 vành khuyên khi R>r>0; Bài 17 vị trí hai đường tròn khi đủ R, r, d. Thiếu dữ kiện hoặc có giá trị mâu thuẫn thì không dựng hình tự động.

**Ví dụ dựng theo dữ kiện:** Bài 17 có hai đường tròn (O; 5 cm), (O′; 3 cm), OO′ = 7 cm: hệ thống nhận bán kính và khoảng cách tâm, dựng hình theo tỉ lệ; khi thiếu hoặc mâu thuẫn số liệu thì không dựng hình giả.
