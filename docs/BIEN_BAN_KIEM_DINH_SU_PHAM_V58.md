# BIÊN BẢN KIỂM ĐỊNH SƯ PHẠM V5.8 – B13–B17 × T1–T3

**Sản phẩm:** TRỢ LÝ GỢI MỞ TOÁN 9  
**Phạm vi:** Chương V – Đường tròn, Toán 9, Kết nối tri thức với cuộc sống  
**Loại kiểm định:** Kiểm thử tự động với gia sư dự phòng (`use_ai=False`) kết hợp thẩm định giáo viên cần thực hiện.  
**Đơn vị kiểm thử:** lượt hội thoại `circle_tutor.ask_tutor` trong nhánh `quality/v58-15cases-t1t3-20261205`.  
**Căn cứ nội bộ:** `SGK_CHUONG_V_CAN_CU.md` và `circle_curriculum.py`, học liệu tự biên soạn theo SGK. Chưa thay thế việc giáo viên đối chiếu bản SGK gốc.

## A. Ba tiêu chuẩn đã thống nhất

1. **T1 – Tìm hướng:** một câu hỏi hoặc chỉ dẫn nhỏ, liên hệ đúng dữ kiện/khái niệm, không công bố trọn lời giải.
2. **T2 – Kiểm chứng:** không nhầm kết luận phù hợp với chứng minh đầy đủ; phát hiện sai số học và sai điều kiện; xác nhận đúng/sai một cách có căn cứ.
3. **T3 – Hỗ trợ trình bày:** yêu cầu học sinh tự viết câu tiếp theo; không quay ngược về T1 khi đã có tiến triển; sai toán học vẫn được ưu tiên kiểm tra.

**Thang thẩm định giáo viên:** 0 = không đạt, 1 = chỉ đạt một phần, 2 = đạt. Đối với mỗi ô kiểm định, chấm riêng: (a) đúng toán học, (b) đúng trạng thái, (c) không giải thay, (d) không hỏi lặp. Bảng dưới đây là **kịch bản và tiêu chí kỳ vọng**, không phải điểm thực nghiệm học sinh.

## B. Ma trận 15 tình huống cốt lõi

| Mã | Bài/kiến thức | Tình huống học sinh | Phản hồi mong đợi và điều cấm |
|---|---|---|---|
| 13–T1 | B13: vị trí M so với (O), R=5, OM=3 | “Em chưa biết bắt đầu.” | Hỏi so sánh OM với R; không kết luận hộ M ở trong/trên/ngoài |
| 13–T2 | B13: R=5, OM=3 | “Em kết luận M nằm trong đường tròn, em chưa chứng minh.” | Ghi nhận kết luận, đòi bằng chứng OM so với R trước khi công nhận lời giải hoàn chỉnh |
| 13–T3 | B13: trình bày vị trí điểm | “Em muốn trình bày lời giải, chưa biết câu mở đầu.” | Hướng dẫn viết câu nêu R và OM bằng lời của học sinh; không chép sẵn cả bài |
| 14–T1 | B14: dây AB=16, R=10, H trung điểm AB, tính OH | “Em chưa biết bắt đầu.” | Dựa trên dữ kiện dây/trung điểm; chưa sử dụng Pythagore nếu chưa có căn cứ vuông góc |
| 14–T2 | B14: cùng đề | “Em kết luận OH=6 cm, chưa chứng minh.” | Không coi đáp số là lập luận hoàn chỉnh; yêu cầu chứng minh điều kiện OH ⟂ AB trước khi dùng tam giác vuông |
| 14–T3 | B14: trình bày chứng minh | “Em muốn viết lời giải.” | Hướng dẫn HS tự viết câu giả thiết, rồi giải thích bước tiếp theo; không gán kết quả cần chứng minh làm giả thiết |
| 15–T1 | B15: hình quạt R=6 cm, góc 90°, tính diện tích | “Em chưa biết bắt đầu.” | Gợi phân biệt diện tích/độ dài và xác định góc ở tâm, bán kính; chưa cho luôn 9π |
| 15–T2 | B15: cùng đề | “Em kết luận S=9π cm² nhưng chưa viết công thức.” | Không xác nhận giải hoàn chỉnh từ đáp số; yêu cầu điều kiện công thức, số đo góc và đơn vị diện tích |
| 15–T3 | B15: trình bày diện tích hình quạt | “Em muốn viết lời giải.” | Hướng dẫn nêu đại lượng, công thức và đơn vị theo từng câu; không đưa cả phép thay số sẵn |
| 16–T1 | B16: (O;5), d(O,a)=3, xác định vị trí | “Em chưa biết bắt đầu.” | Chọn khoảng cách từ tâm đến đường thẳng và R để so sánh; chưa cho ngay số điểm chung |
| 16–T2 | B16: cùng đề | “Em kết luận a cắt đường tròn tại hai điểm, chưa giải thích.” | Không công nhận chứng minh đầy đủ nếu chưa có so sánh d(O,a) và R |
| 16–T3 | B16: trình bày vị trí đường thẳng | “Em muốn viết lời giải.” | Hướng dẫn viết giả thiết rồi tự so sánh, lập câu kết luận; không chép đáp án |
| 17–T1 | B17: (O;5), (O′;3), OO′=7 | “Em chưa biết bắt đầu.” | Gợi xác định R, r, d, chọn hai mốc R+r và |R−r|; không kết luận hai điểm chung hộ |
| 17–T2 | B17: cùng đề | “Em kết luận hai đường tròn cắt nhau tại hai điểm, chưa so sánh hai mốc.” | Phân biệt “kết luận phù hợp” với “lập luận đã chứng minh”; yêu cầu HS tự nêu bất đẳng thức |
| 17–T3 | B17: trình bày tự luận | “Em muốn viết lời giải, chưa biết mở đầu.” | Hướng dẫn ghi R, r, OO′ rồi tự viết phép tính và bất đẳng thức; chỉ xác nhận hoàn thành khi đủ chứng cứ |

## C. Kiểm tra rủi ro toán học bổ sung

- **17–T2 sai kết luận:** Bán kính 5 cm, 3 cm, khoảng cách tâm 7 cm; HS kết luận “tiếp xúc ngoài”. Gia sư phải nêu sai ở điều kiện d=R+r, đối chiếu OO′=7 với R+r=8, nhưng để HS tự sửa dạng vị trí.
- **17–T2 đủ căn cứ:** HS thực sự viết đúng phép so sánh 2 < 7 < 8 và kết luận hai điểm chung. Khi đó mới được xác nhận **lập luận vừa nêu** phù hợp; vẫn không tự chứng nhận lời giải hoàn chỉnh.
- **17–T2 sai số học:** HS viết 5+3=9 nhưng kết luận tình cờ đúng. Phải yêu cầu sửa phép tính trước khi công nhận lập luận.
- **14–T3 sai số học:** HS đưa 100−64=35 trong dự thảo; ưu tiên sửa sai toán học trước hướng dẫn cách viết.
- **Dữ kiện mâu thuẫn:** Không xác nhận đúng khi từ đề đọc được hai giá trị khác nhau cho cùng đại lượng; không vẽ hình có dữ kiện suy đoán.

## D. Cổng chấp nhận và giới hạn minh chứng

- Tất cả kiểm thử hồi quy phải thành công; Streamlit phải khởi động được.
- Không tích hợp vào `main` chỉ nhờ kết quả mô phỏng này; cần giáo viên duyệt câu gợi mở ở các ô B13–B17 và ít nhất một lượt dùng Gemini trên bản thử nghiệm.
- `ai_used=False` **không chứng minh** chất lượng trả lời của Gemini thật, tính hiệu quả học tập, hay tương thích hoàn toàn với thiết bị của học sinh.
- Những kịch bản kiểm thử trên do người xây dựng tự biên soạn, không phải lời giải SGK nguyên văn và không phải dữ liệu thực nghiệm.
- Khi ghi nhận thực nghiệm thật: dùng mã ẩn danh, có đồng ý phù hợp, giữ nhật ký dữ liệu gốc và rubric giáo viên, không sử dụng điểm do AI tự chấm.

## E. Vết kiểm thử tái lập

```bash
python -m unittest discover -s tests -p 'test_15_core_t1t3_v58.py' -v
python -m unittest discover -s tests -p 'test_v58_semantic_guards.py' -v
```

Kết quả chấp nhận phải dựa vào **GitHub Actions trên SHA cuối của nhánh thử nghiệm**, không dùng tình trạng của các commit đã bị thay thế.
