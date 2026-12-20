# V7.5 — Chuẩn bị thực nghiệm và trình diễn KHKT

Nền ổn định đã nghiệm thu: V7.4 `a2f0210b`.
Nhánh sao lưu: `backup/main-v74-before-v75-20261220`.

## Phạm vi
- V7.5.1: kiểm tra lượt học thật qua AppTest và trình duyệt giả lập; T1, sửa
  kết luận sai, T2, T3, qua Nhật ký rồi trở về cùng lượt; vận dụng độc lập,
  nộp phiếu không tự chấm. Ẩn dòng debug kỹ thuật khỏi giao diện học sinh;
  nhãn nguồn phản hồi và dữ liệu nhật ký vẫn giữ nguyên.
- V7.5.2: mở rộng bộ lọc định dạng lời giải nhiều bước (Markdown/đánh số);
  kiểm tra phản hồi mô hình giả lập xấu được chuyển về gợi mở dự phòng,
  kiểm tra gợi ý một bước hợp lệ. Không gọi API thật, không khẳng định AI
  trả lời đúng mọi bài.
- V7.5.3: 70 tình huống độc lập B13–B17, 280 lượt hội thoại T1/T2 sai/T2
  sửa đúng/T3; đối chiếu tọa độ, bán kính, khoảng cách, góc bằng phép tính
  độc lập. Chạy thêm toàn bộ bộ hồi quy Geometry Constraint Engine cũ.
- V7.5.4: phiếu chuẩn bị đợt theo thiết kế V7.2 đã duyệt, xem số phân công
  A/B, nhắc mã cố định và lịch 35 + 90 + 35 phút. Giữ nguyên 40 mã dự kiến,
  đề A/B, rubric 0–3 x 5, CSV V7.1, quy định chấp thuận và chấm độc lập.
  Số 40 là kế hoạch, không phải số học sinh thực tế.
- V7.5.5: báo cáo mô tả TXT mới từ chính số tổng hợp V7.1 (không mã HS,
  tách giả lập/thực), mức đầy đủ, trung vị, giới hạn nghiên cứu. Không xuất
  báo cáo mới cho đợt thật có dưới 5 cặp. Giữ nguyên xuất CSV cũ để tương thích.
- V7.5.6: workflow kiểm định V7.5, artefact JSON có mã commit, kết quả,
  checksum các mô-đun bảo toàn và ảnh màn hình dữ liệu giả lập. Chỉ merge khi
  toàn bộ workflow PR và nhánh ứng viên thành công.

## Trình diễn trước hội đồng (dùng dữ liệu giả lập riêng)

1. Mở bản chính, xác nhận mã bản triển khai. Không dùng mã/điểm thật trong demo.
2. Nhập một bài luyện giả định B13 (không dùng đề đo A/B); gửi câu chưa biết,
   một kết luận sai, sửa đúng, yêu cầu hướng dẫn trình bày. Đọc nhãn nguồn,
   phân biệt nhận xét kết quả với xác nhận hoàn thành.
3. Xem hình theo dữ kiện; giải thích hình minh họa không thay chứng minh.
   Khi chưa nhận đủ quan hệ, ứng dụng cần nói chưa đủ dữ kiện thay vì đoán.
4. Chuyển Nhật ký và quay lại; có thể làm bài vận dụng độc lập khi sẵn sàng.
   Không xem công cụ như một bộ chấm điểm tự động.
5. Đăng nhập Góc giáo viên, chọn KHKT → V7.1 → Kiểm thử giả lập, mã TEST01,
   số dự kiến 40; mở phiếu V7.5 để xem phân công 20/20 và 80 dòng điểm trống.
   Tải/mở phiếu, nhập CSV giả lập đúng phạm vi; đọc tỷ lệ hoàn thành cặp,
   tổng hợp trước–sau, xuất báo cáo mô tả. Không trình bày điểm giả lập như
   số liệu thật. Đăng xuất giáo viên.
6. Mở GitHub Actions và artefact kỹ thuật tương ứng mã; nêu giới hạn kiểm định
   offline. Không suy ra hiệu quả học tập từ số ca kỹ thuật đạt.

## Trước khi tiếp xúc học sinh
Duyệt quy trình với nhà trường và có đồng thuận chủ thể phù hợp; xác định
đúng mã phần mềm dùng cho đợt mới. Nếu một đợt đã bắt đầu ở mã cũ, không
trộn số đo giữa các phiên bản; giữ dữ liệu gốc. Tệp kế hoạch cũ chỉ dùng khi
đúng mã đợt/n/phiên bản; nếu chưa đo, tải bảng trống mới theo mã đã chốt.
Không cung cấp họ tên, ảnh, bài làm hoặc hội thoại trong CSV. Số liệu thực
phải do giáo viên chấm độc lập, không được thay bằng số giả lập.

Không có nhóm đối chứng; không khẳng định tác động nhân quả. Kiểm định kỹ thuật
không chứng minh sự tương đương thực nghiệm của A/B hoặc hiệu quả trên 40 HS.
