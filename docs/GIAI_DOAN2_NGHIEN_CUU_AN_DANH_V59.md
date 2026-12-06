# GIAI ĐOẠN 2 — NHẬT KÝ CHỈ SỐ ẨN DANH VÀ ĐÁNH GIÁ TOÁN 9 (THỬ NGHIỆM)

**Tên đề tài KHKT giữ nguyên:** Thiết kế và đánh giá chatbot gia sư AI với cơ chế gợi mở thích ứng nhằm hỗ trợ học sinh lớp 9 tự giải toán.

**Phiên bản nghiên cứu:** V5.9 thử nghiệm. **Phạm vi:** 5 bài B13–B17, Chương V, Toán 9 Kết nối tri thức.  
**Ứng dụng chính thức V5.8.1 không bị thay đổi** trong khi kiểm định nhánh này.

## 1. Mục tiêu và ranh giới dữ liệu

Tách riêng hai loại hồ sơ:

- **Hội thoại học tập:** văn bản đề, cách làm và các câu trả lời AI chỉ nằm trong phiên học và trong bản JSON đầy đủ khi học sinh *chủ động tải xuống*. Bản JSON đầy đủ **KHÔNG phải** dữ liệu ẩn danh, không gửi cho nhóm nghiên cứu khi chưa có quy trình chấp thuận rõ ràng.
- **Nhật ký chỉ số nghiên cứu (CSV):** chỉ lưu các trường có trong danh sách cố định: `schema,study_code,session_key,lesson,turn,stage,channel,gemini_requested,guard_applied,hint_level,completed,closed`. Không ghi tên, trường, lớp, số điện thoại, nội dung đề, câu trả lời, ảnh, giọng nói, IP hay thời điểm chính xác.

Mã học sinh chỉ dạng `HS01`–`HS999`, **không dùng tên thật hoặc mã học sinh trong hệ thống nhà trường**. Mã này vẫn là dữ liệu có thể liên kết khi giáo viên có bảng đối chiếu; cần bảo vệ bảng đối chiếu và không đưa lên GitHub. Mã phiên là chuỗi ngẫu nhiên 12 ký tự hệ 16, chỉ giúp nhận diện lượt học trong CSV.

**Mặc định tắt.** Trước lượt học, học sinh nhìn thấy quyền chọn bật ghi chỉ số; chỉ bật trong trường hợp được nhà trường, phụ huynh và học sinh chấp thuận theo quy trình nghiên cứu. Việc đánh dấu ô đồng ý trong giao diện **không thay thế sự đồng ý của phụ huynh**.

**Không tự ghi lên máy chủ:** các chỉ số chỉ nằm trong bộ nhớ phiên trình duyệt và được xuất bằng nút tải CSV. Bản này **chưa có kho lưu trữ từ xa có phân quyền, mã hóa và sao lưu**; SQLite Streamlit Cloud không phải kho dữ liệu bền vững. Giữ nguyên mã nguồn và dữ liệu học sinh tách biệt; tuyệt đối không đưa CSV thực nghiệm lên GitHub Issues hay repository công khai.

## 2. Quy trình thu thập thử nghiệm

1. Sau khi hoàn thành phê duyệt thực nghiệm, giáo viên cấp mã `HSxx` để thay tên thật. Chỉ lưu bảng ghép mã với danh tính ở nơi riêng, do nhà trường kiểm soát.
2. Mỗi lượt học, học sinh chọn đề B13–B17, nhập mã và **tùy chọn** bật "Nhật ký nghiên cứu ẩn danh". Nếu không bật thì không có bản ghi nghiên cứu.
3. Trong từng lượt gia sư: ghi bài, trạng thái T1–T3, nguồn trả lời, mức gợi ý và liệu bộ kiểm soát đã can thiệp. **Không coi `completed` là điểm số**.
4. Học sinh hoặc người tổ chức tải CSV chỉ số, chuyển cho giáo viên qua kênh lưu trữ được nhà trường phê duyệt; **không nộp bản hội thoại JSON**.
5. Giáo viên dùng mật khẩu `ADMIN_PASSWORD` để vào Góc giáo viên → "KHKT: minh chứng ẩn danh", tải các CSV đã kiểm tra rồi nhận thống kê số lượt, trạng thái, can thiệp.
6. Giáo viên **tự chấm** bài làm trước–sau bằng rubric 5 tiêu chí, 0–3 điểm/mục. Có thể dùng mẫu CSV, nhập thủ công và xuất bộ dữ liệu ẩn danh.
7. Chỉ tổng hợp điểm những mã học sinh có **đủ cặp Trước–Sau**; không điền giá trị thiếu, không khẳng định tác động nhân quả.

### Tránh nhầm lẫn với bảng đánh giá S0–S3 cũ

Chức năng SQLite `storage.py` và các biểu mẫu S0–S3 trước đây được giữ lại để tương thích với kết quả cũ, **không được dùng làm minh chứng V5.9**. Lưu nguyên văn nhật ký lên SQLite trên giao diện học sinh bị tắt mặc định; chỉ khi admin chủ động đặt `ALLOW_LEGACY_RAW_PILOT_STORAGE=true` thì công cụ lưu thử dữ liệu giả mới hiện lại. **Không bật khóa đó cho học sinh thật.**

## 3. Rubric chấm bằng chứng trực tiếp (0–3 mỗi mục)

| Tiêu chí | 0 — Chưa thể hiện | 1 — Cần hỗ trợ nhiều | 2 — Tương đối đúng, còn thiếu | 3 — Độc lập, có căn cứ |
|---|---|---|---|---|
| Hiểu đề và xác định dữ kiện | Không xác định được dữ kiện | Xác định một số dữ kiện nhờ gợi ý trực tiếp | Xác định phần lớn, còn bỏ sót/nhầm chi tiết | Đọc đúng đầy đủ dữ kiện và yêu cầu |
| Lựa chọn kiến thức và hướng giải | Không chọn được hướng | Chỉ chọn được sau khi GV nêu gần như toàn bộ hướng | Có hướng phù hợp nhưng cần điều chỉnh nhỏ | Chọn đúng hướng và giải thích được lựa chọn |
| Lập luận toán học có căn cứ | Kết luận không căn cứ hoặc lập luận không có | Chỉ lập luận được sau nhiều trợ giúp | Lập luận cơ bản đúng, thiếu căn cứ/điều kiện áp dụng | Lập luận chính xác và viện dẫn đầy đủ |
| Phát hiện và tự sửa sai | Không phát hiện lỗi ngay cả khi được nhắc | Sửa được khi GV chỉ rõ lỗi và đáp án | Nhận diện và sửa phần lớn lỗi nhờ câu hỏi định hướng | Chủ động phát hiện, giải thích và tự khắc phục |
| Trình bày lời giải | Không trình bày được bước toán | Trình bày rời rạc, GV cần viết mẫu | Có bố cục nhưng còn thiếu lời dẫn/đơn vị/căn cứ | Tự trình bày mạch lạc, chính xác, đầy đủ |

Giáo viên chấm 0–3 theo **bài làm độc lập**. Nếu đề không tạo cơ hội quan sát một tiêu chí (ví dụ không có lỗi để sửa), phải thiết kế lại công cụ đo hoặc ghi nhận riêng; **không tự cho 0 hay 3**. Bộ CSV hiện chưa hỗ trợ khuyết dữ liệu theo từng tiêu chí: chỉ nhập khi có đủ minh chứng chấm cả năm mục.

**Cần hai mẫu đề tương đương** trước và sau (mã `A` hoặc `B`) đã được hội đồng/giáo viên kiểm duyệt, không dùng chính đáp án công khai trong GitHub làm bài kiểm tra kín. Điểm trước/sau phải được chấm bằng một hướng dẫn thống nhất, có thể chấm chéo để đánh giá độ nhất quán.

## 4. Dữ liệu và phân tích

`research_data_v59.py` cung cấp giao diện tạo, kiểm tra, xuất/nhập CSV với **danh sách cột cố định**. Tệp thừa trường như `name`, `problem`, `messages`, hoặc mã dạng tên thật bị từ chối. Một phiên tối đa 150 lượt; tệp nhập tối đa 1 MB, tối đa 3.000 dòng.

**Bảng thống kê dùng nội bộ giáo viên:** số mã học sinh, số phiên, số lượt, số phiên đã hoàn thành, số lượt can thiệp, phân bố trạng thái. Số liệu này chỉ cho biết cách chatbot được sử dụng, không đo độ chính xác mọi câu trả lời.

**Đánh giá trước–sau:** trung bình từng tiêu chí 0–3 trên các mã có đủ hai lần đo, chênh lệch quan sát được = Sau − Trước. Báo cáo rõ `n`, mã chưa đủ cặp bị loại khỏi đối chiếu. Mọi phát biểu về hiệu quả hoặc quan hệ nhân quả đòi hỏi thiết kế, nhóm so sánh và dữ liệu nghiên cứu phù hợp; chức năng này không tự suy diễn.

## 5. Cổng nghiệm thu trước khi dùng thực nghiệm

- [ ] Bộ kiểm thử hồi quy, kiểm thử schema không rò rỉ văn bản và Streamlit smoke đều đạt
- [ ] Kiểm tra thực tế bật/tắt nhật ký: **mặc định tắt**, khi bật chỉ tải được CSV chỉ số
- [ ] Thử nhập CSV hợp lệ và CSV có trường `messages` hoặc thông tin cá nhân: tệp chứa trường ngoài danh sách phải bị từ chối
- [ ] Xác nhận người chưa đăng nhập không xem được bảng giáo viên; admin đăng xuất phải chặn truy cập
- [ ] Đánh giá rubric bằng dữ liệu giả (không phải dữ liệu nghiên cứu); không có cặp thì không hiển thị biểu đồ trước–sau
- [ ] Nhà trường phê duyệt đề cương nghiên cứu, quyền đồng ý của phụ huynh/học sinh, mục tiêu thu thập, thời hạn lưu giữ, cách xóa và nơi cất giữ tệp
- [ ] Quyết định và triển khai kho bền vững có phân quyền và sao lưu nếu thực nghiệm yêu cầu lưu trực tuyến. **Không dùng SQLite Community Cloud làm kho chính thức**
