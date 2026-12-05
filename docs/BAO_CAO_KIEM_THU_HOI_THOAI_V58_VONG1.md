# Biên bản kiểm thử hội thoại thực tế V5.8 – vòng 1 (B13–B17)

**Ngày kiểm thử:** 05/12/2026 (giờ Việt Nam)  
**Ứng dụng:** TRỢ LÝ GỢI MỞ TOÁN 9 — Streamlit thử nghiệm trên nhánh `v55-unified-chapter-v-pedagogy-20261203`  
**Mã xác nhận cuối vòng:** `d100bef3`  
**Đề tài KHKT:** Thiết kế và đánh giá chatbot gia sư AI với cơ chế gợi mở thích ứng nhằm hỗ trợ học sinh lớp 9 tự giải toán  
**Nguồn quan sát:** ảnh chụp giao diện và phản hồi được giáo viên gửi trong quá trình kiểm thử; nội dung kiểm thử là tình huống giả định, **không phải kết quả thực nghiệm trên học sinh thật**.

## 1. Tình trạng các bài theo lượt kiểm thử trực tiếp

| Bài | Trạng thái và tình huống đã thử | Kết quả quan sát | Nguồn phản hồi trong ảnh | Phạm vi chưa chứng minh |
|---|---|---|---|---|
| B13 – Mở đầu về đường tròn | T2: HS nhầm điểm M nằm trên đường tròn dù OM=3<R=5; T3: HS sửa kết luận rồi yêu cầu hướng dẫn trình bày | T2 không công nhận sai lầm; T3 ban đầu tự kết thúc sớm, sau sửa bản `d100bef3` tiếp tục gợi mở, không khóa hội thoại | T2: bộ kiểm chứng chung Chương V; T3 cuối: kiểm chứng toán học + gợi mở B13 | Chưa thử trực tiếp T1 và nhiều biến thể đề |
| B14 – Cung và dây | T1: từ OA=OB, AH=HB tìm chứng minh OH ⟂ AB; T2: HS dùng điều phải chứng minh làm giả thiết; T3: từ hai tam giác bằng nhau suy ra góc tại H rồi quan hệ kề bù | T1 đúng hướng; T2 nhận ra thiếu căn cứ; T3 ban đầu gộp góc và vuông góc, sau sửa `5298d6b5` gợi đúng từng bước | Gemini cho nhiều lượt; lượt kiểm tra kề bù dùng học liệu giáo viên dự phòng | Chưa đủ chứng cứ để kết luận AI luôn phát hiện mọi suy luận vòng tròn |
| B15 – Độ dài cung, diện tích | T1: tìm công thức/quan hệ 90° với hình tròn; T2: HS nhầm diện tích hình quạt thành toàn hình tròn; T3: hướng dẫn thay số khi HS đã tự viết công thức | T1 và T3 đúng tiến trình, T2 ngăn công thức sai; không giải thay | T1, T3: Gemini; T2: kiểm chứng sai lầm B15 | Hình vẽ hình quạt **chưa xuất hiện**; chưa thử các dạng độ dài cung và diện tích vành khuyên thực tế |
| B16 – Đường thẳng và đường tròn | T2: HS kết luận tiếp xúc dù khoảng cách tâm–đường thẳng 3<R=5; T3: sau sửa kết luận, HS muốn viết tự luận | T2 phát hiện sai, T3 hướng dẫn bước mở đầu và giữ `writing` | Gemini | Phản hồi T2 có gợi trước cụm “khi đường thẳng cắt đường tròn”; **chưa có hình vẽ hỗ trợ**, chưa thử trực tiếp T1 |
| B17 – Vị trí tương đối hai đường tròn | T2: kết luận đúng nhưng thiếu bất đẳng thức; T3: viết phép so sánh và lời giải; yêu cầu xác nhận hoàn thành | Phân biệt kết luận với chứng minh; sửa nhầm `writing` thành `concluded` ở `178b2dea`; xác nhận hoàn thành khi học sinh viết đủ và khóa phiên | T2: kiểm chứng theo dữ kiện; T3: Gemini; hoàn thành: đánh giá kết thúc bài học | Chưa kiểm thử T1 trực tiếp trong vòng này, chưa đánh giá mọi dạng hai đường tròn |

**Lưu ý:** Các kết luận trên chỉ áp dụng cho hội thoại mẫu, không đồng nghĩa mọi biến thể đều chính xác. Các kiểm thử tự động B13–B17 × T1–T3 và hồi quy toán học đã chạy trong GitHub Actions riêng biệt.

## 2. Các lỗi đã được sửa và được xác nhận lại

| Lỗi | Biện pháp | Mã thử nghiệm sau khi sửa | Bằng chứng |
|---|---|---|---|
| B14 T3 gộp suy ra hai góc với kết luận vuông góc | Quy tắc từng bước + lọc câu trả lời Gemini vượt bước | `5298d6b5` | Ảnh T3 câu hỏi quan hệ hai góc tại H, sau đó hỏi kề bù |
| B17 T2 ghi sai trạng thái `writing` khi học sinh muốn kiểm tra kết luận | Phân biệt “chưa trình bày” và “muốn viết”; đồng bộ sidebar theo bài | `178b2dea` | Ảnh T2 hiển thị `concluded` và yêu cầu bổ sung bất đẳng thức |
| B13 T3 tự thông báo hoàn thành/khóa hội thoại dù HS muốn luyện trình bày | Giữ xác nhận toán học, chỉ khép phiên khi HS có ý định kết thúc | `d100bef3` | Ảnh T3 cuối hiển thị `writing`, còn ô hội thoại, gợi câu mở đầu |

GitHub PR liên quan: #17, #18, #19. Bản chính thức trên nhánh `main` vẫn chưa nhận các thay đổi V5.8.

## 3. Hạng mục còn thiếu – ưu tiên hoàn thiện trước khi phát hành

| Mức | Hạng mục | Tiêu chí chấp nhận |
|---|---|---|
| P1 | B15 – hình vẽ đúng dữ kiện hình quạt tròn | Hiển thị bán kính, góc ở tâm, phần quạt khi nhận diện đúng dữ kiện; không suy đoán nếu thiếu dữ kiện; có cảnh báo khi là minh họa |
| P1 | B16 – hình đường thẳng và đường tròn | Biểu diễn d(O,a) và R đúng tương quan khi dữ kiện đủ; không đánh dấu tiếp tuyến hoặc giao điểm sai; có bài kiểm thử trường hợp d<R, d=R, d>R |
| P1 | Phản hồi T2 không tiết lộ đáp án trước | Ở B16, không dùng cụm xác định sẵn loại vị trí khi học sinh chưa tự sửa kết luận |
| P2 | Kiểm soát câu hỏi kép/lặp lại | B13 T2 và các dạng tương tự chỉ yêu cầu một hành động mới sau khi ghi nhận điều HS đã biết |
| P2 | Lời khen có căn cứ | Tránh “đã nắm rất chắc”, “hoàn hảo” khi chưa có bằng chứng qua bài giải thực |
| P2 | Nhãn phiên bản ở giao diện | Không hiển thị “V5.7” trong sidebar của nhánh V5.8 thử nghiệm; bản main tiếp tục giữ nhãn thực tế của nó |
| P2 | Hoàn thiện các ô kiểm thử trực tiếp chưa được thử | B13/T1, B16/T1, B17/T1 và bổ sung dạng bài khác mỗi bài |

## 4. Đề xuất cổng phát hành V5.8

1. Giữ nguyên `main` trong khi hoàn thiện các mục P1 trên nhánh thử nghiệm riêng.
2. Với các sửa đổi mới, có kiểm thử hồi quy toán học và smoke khởi động Streamlit, song song kiểm thử thủ công ít nhất một tình huống mới có Gemini.
3. Người phụ trách chuyên môn đối chiếu các phát biểu toán học với SGK Toán 9 Kết nối tri thức.
4. Hoàn thiện hồ sơ đánh giá chất lượng thực nghiệm (mã học sinh ẩn danh, minh chứng có sự đồng ý, rubric đánh giá trước/sau) **sau khi** có bản chạy ổn định.
5. Khi đã đủ bằng chứng, tạo PR phát hành từ thử nghiệm sang `main`, sao lưu trước khi tích hợp, xác nhận SHA trên Streamlit chính thức.

**Không coi vòng kiểm thử thủ công này là kết quả chứng minh hiệu quả học tập hay bằng chứng dự thi cuối cùng.**
