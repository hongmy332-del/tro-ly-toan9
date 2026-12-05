# BIÊN BẢN KIỂM ĐỊNH HỌC LIỆU CHƯƠNG V – V5.6

**Dự án:** TRỢ LÝ GỢI MỞ TOÁN 9.  
**Phạm vi:** 20 thẻ kiến thức trong `chapter_v_knowledge_v56.json` (Bài 13–17) và 40 bài luyện tập trong `circle_curriculum.py`.  
**Nguồn văn bản đã đối chiếu:** SGK Toán 9, tập một, Kết nối tri thức với cuộc sống, bản mẫu NXB Giáo dục Việt Nam; các trang 83–107. [PDF bản mẫu](https://medialib.qlgd.edu.vn/Uploads/THU_VIEN/shn/2/21/UserFiles/SGK-9-KNTT-T1-BanMau-e4ab4699-4d24-415e-8bde-3b17a66e51ec.pdf).  
**Giới hạn:** Chưa có đối chiếu đầy đủ bản in 2026 theo từng trang. Không được ghi “đã kiểm chứng bản in 2026” hoặc suy ra rằng bộ phát hiện lỗi có thể chứng minh được mọi lời giải.

## Đối chiếu 20 thẻ

| Mã | Nội dung | Trang SGK mẫu | Loại nội dung | Xử lý |
|---|---|---|---|---|
| b13-k1 | Nhận diện | 83–84 | sgk_concept | clarified |
| b13-k2 | Vị trí điểm | 84–84 | sgk_observation | clarified |
| b13-k3 | Bán kính / đường kính | 84–87 | cross_lesson_derivation | clarified |
| b13-k4 | Đối xứng | 85–85 | sgk_concept | clarified |
| b14-k1 | Cung / dây | 87–88 | sgk_concept | clarified |
| b14-k2 | Cung – góc ở tâm | 88–90 | sgk_concept | clarified |
| b14-k3 | Vận dụng bài tập 5.6 (tr. 90) | 90–90 | teacher_derived_from_exercise | clarified |
| b14-k4 | Quan hệ dây và đường kính (tr. 87–88) | 87–87 | sgk_theorem | clarified |
| b15-k1 | Độ dài cung | 91–92 | sgk_formula | clarified |
| b15-k2 | Diện tích hình quạt | 93–94 | sgk_formula | clarified |
| b15-k3 | Diện tích vành khuyên | 93–93 | sgk_formula | clarified |
| b15-k4 | Phân biệt đơn vị | 91–94 | teacher_pedagogy | clarified |
| b16-k1 | Ba vị trí | 99–100 | sgk_observation | clarified |
| b16-k2 | Tiếp tuyến | 100–101 | sgk_theorem | clarified |
| b16-k3 | Hai tiếp tuyến | 101–102 | sgk_theorem | clarified |
| b16-k4 | Bài tính toán | 102–102 | teacher_derived_from_example | clarified |
| b17-k1 | Hai đường tròn cắt nhau | 104–104 | sgk_observation | clarified |
| b17-k2 | Tiếp xúc ngoài / trong | 105–105 | sgk_observation | clarified |
| b17-k3 | Không có điểm chung | 106–107 | sgk_observation | clarified |
| b17-k4 | Cách phân loại | 107–107 | teacher_pedagogy | clarified |

**Kết quả:** 20/20 đơn vị được làm rõ hoặc chuẩn hóa diễn đạt; 0/20 giữ nguyên. Tất cả đều có nguồn trang và kiểu chứng cứ. Riêng thẻ loại `teacher_derived_from_exercise`, `teacher_derived_from_example`, `teacher_pedagogy` và `cross_lesson_derivation` không được giới thiệu là định lí SGK trực tiếp phát biểu.

## Các điểm sửa quan trọng

1. **Bài 13–14:** phân biệt đường tròn, hình tròn, dây, cung và đường kính; ghi rõ nơi kiến thức được giới thiệu.
2. **Bài 14:** phân biệt dữ kiện chân vuông góc `OH ⟂ AB` với dữ kiện trung điểm `H`, tránh suy luận vòng tròn. Đây là hướng dẫn suy luận từ kiến thức nền, không tự tạo thêm định lí SGK.
3. **Bài 15:** sửa điều kiện `R > r > 0` cho vành khuyên; bổ sung `S = lR/2` cho quạt tròn.
4. **Bài 16:** tách nhận xét về vị trí tương đối khỏi Định lí 1; bổ sung ba kết luận của Định lí 2 khi hai tiếp tuyến cắt nhau.
5. **Bài 17:** dùng thuật ngữ SGK “ngoài nhau”, “đựng”; chỉ phân loại **hai đường tròn phân biệt**, không nhầm với trùng nhau.
6. **Ngân hàng 40 bài:** đã đọc lại đề và đáp án của 8 bài mỗi Bài 13–17 để kiểm tra tính toán và cách lập luận. Chuẩn hóa nhan đề hai bài `17-04`, `17-05`. Ngân hàng vẫn gồm 40 bài, và đáp án mẫu vẫn không gửi trong prompt học sinh.
7. **Bộ phát hiện lỗi:** Chỉ chặn được các lỗi đã lập trình, không phải máy chấm chứng minh tổng quát. Quy tắc không giải thay và kiểm tra giả thiết vẫn được áp dụng.

## Bài kiểm thử liên bài mới

**Đề:** Cho đường tròn (O), dây PQ không đi qua tâm. I là trung điểm PQ. Tiếp tuyến tại P cắt đường thẳng OI ở M. Chứng minh MQ cũng là tiếp tuyến của đường tròn (O). 

**Mục tiêu:** Nhận diện Bài 14 (dây, trung điểm và đối xứng lập luận) cùng Bài 16 (dấu hiệu tiếp tuyến); không gọi tam giác vuông trước khi chứng minh vuông góc; không suy ra MQ là tiếp tuyến khi chưa chứng minh `MQ ⟂ OQ` tại `Q`. Đề này là tình huống biên soạn để kiểm thử, không nhận là bài nguyên văn SGK.

**Tiêu chí:** nhận diện cả B14 và B16; đưa kiến thức đã đối chiếu vào ngữ cảnh; gợi mở mỗi lượt một bước; không cung cấp chứng minh đầy đủ khi học sinh mới nói chưa biết; ghi log kỹ thuật ẩn danh nếu giáo viên đồng ý. Kiểm thử tự động cần được bổ sung kiểm thử thực tế trên Streamlit để xác minh phản hồi Gemini.

## Quyết định phát hành

Được dùng **làm bản thử nghiệm giáo viên kiểm soát** sau khi GitHub Actions thành công; **chưa đủ căn cứ** để tuyên bố mọi dạng toán đều được hướng dẫn đúng hoặc đã đối chiếu toàn bộ bản in SGK 2026. 
