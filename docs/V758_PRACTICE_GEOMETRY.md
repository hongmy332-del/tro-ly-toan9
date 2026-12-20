# V7.5.8 — Dựng hình 5 bài luyện DOT01

Hotfix từ V7.5.7 (2d6a07d1), không đổi rubric, CSV, nội dung đề A/B hay T1–T3.
Nhận diện các họ đề có cấu trúc đầy đủ đã duyệt, không gửi đề đến AI để dựng các hình này.
- P1: điểm I, X, Y, Z theo giả thiết, không vẽ đường tròn cần chứng minh.
- P2: đường tròn và hai cung đã cho; bán kính minh họa, không ghi số đo cung cần tính.
- P3: hai hình riêng: hình quạt và vành khuyên.
- P4: hai tiếp tuyến, bán kính vuông góc, không ghi độ dài cần tính hay ký hiệu bằng nhau cần chứng minh.
- P5: ba lựa chọn độc lập theo khoảng cách tâm; không ghi kết luận vị trí tương đối.
Bộ kiểm tra tự động kiểm tra tọa độ, ràng buộc, số đo, các câu biến thể, trường hợp không hợp lệ, và payload của cả 8 hình trên Streamlit desktop/mobile. Kiểm tra browser CI không tải GeoGebra từ bên ngoài; cần xác minh hiển thị applet trên bản triển khai thực tế.
Không tuyên bố đủ mọi bài Chương V; dạng không hỗ trợ vẫn sử dụng cơ chế cũ có kiểm chứng.
Khi chưa bắt đầu thu thập dữ liệu thật, có thể cố định mã triển khai mới sau nghiệm thu và tải lại CSV trống; không trộn phiên bản trong cùng đợt.
