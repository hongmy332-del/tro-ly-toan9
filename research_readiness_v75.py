"""V7.5 preparation and reporting, using the unchanged V7.1 scoring contract.

No identity, student observations, pupil codes, filenames, API calls or storage.
A plan/report is not consent, independent evidence or proof of learning efficacy.
"""
from collections import Counter
from research_protocol_v71 import planned_rows, validate_plan
from research_data_v59 import RUBRIC_KEYS, RUBRIC_LABELS

# From the teacher-approved V7.2 design; the actual test papers and scoring
# answers remain with the teacher, never shipped to the student interface.
SCHEDULE = (
    ("Đo trước", "35 phút", "Đề A/B theo phân công. Làm độc lập, không chatbot/tài liệu; giữ kín điểm và đáp án."),
    ("Phiên 1", "30 phút", "B13–B14: xác định dữ kiện, tự tìm hướng giải và kiểm chứng."),
    ("Phiên 2", "30 phút", "B15: tự chọn công thức, sửa sai, trình bày từng bước."),
    ("Phiên 3", "30 phút", "B16–B17: kiểm chứng vị trí tương đối và lập luận."),
    ("Đo sau", "35 phút", "Đề còn lại, cùng điều kiện; làm độc lập, không chatbot/tài liệu."),
)
CHECKLIST = (
    "Nhà trường chấp thuận; phụ huynh/người giám hộ và học sinh tự nguyện đồng ý; có thể rút lui.",
    "Đề A/B và rubric 15 điểm đã duyệt; kiểm tra độ khó tương đương, ghi rõ nếu chưa có thử nghiệm tương đương.",
    "Xác nhận số người dự kiến, mã đợt, phiên bản phần mềm cố định và phương án thiết bị/AI/bảo vệ dữ liệu.",
    "Kiểm tra thử bằng dữ liệu giả lập riêng; không dùng lại điểm giả lập cho đợt thật.",
    "Chuẩn bị bài luyện riêng cho ba phiên; không đưa đề đo, đáp án hoặc dữ liệu cá nhân vào chatbot.",
    "Chấm độc lập theo rubric 0–3 từng mục; không xem điểm trước khi chấm sau; ghi thiếu cả phiếu nếu vắng.",
    "Lưu bản gốc ngoại tuyến ở nơi được phép; không đổi số dự kiến để loại ca thiếu; chỉ báo cáo tổng hợp.",
)

def plan_counts(kind, batch, n, revision):
    rows = planned_rows(kind, batch, n, revision)
    counts = Counter((r["phase"], r["form"]) for r in rows)
    return {"planned_n": n, "rows": len(rows), "A_before": counts["Trước", "A"],
            "B_before": counts["Trước", "B"], "A_after": counts["Sau", "A"],
            "B_after": counts["Sau", "B"]}

def preparation_text(kind, batch, n, revision, deployed):
    validate_plan(kind, batch, n, revision)
    c = plan_counts(kind, batch, n, revision)
    notice = ("GIẢ LẬP – không dùng làm minh chứng học tập" if kind == "synthetic"
              else "KẾ HOẠCH DỰ KIẾN – không phải xác nhận đã đủ điều kiện hay đã thực nghiệm")
    lines = ["TRỢ LÝ GỢI MỞ TOÁN 9 – PHIẾU CHUẨN BỊ V7.5", notice,
             f"Mã đợt: {batch}; nguồn: {kind}; số dự kiến: {n}; mã phần mềm cố định: {revision}",
             f"A trước/B sau: {c['A_before']}; B trước/A sau: {c['B_before']}; số dòng CSV: {c['rows']}.",
             "Mã lẻ A trước/B sau; mã chẵn B trước/A sau. Phân công xen kẽ, không phải phân nhóm ngẫu nhiên."]
    if deployed != revision:
        lines.append("CẢNH BÁO: mã đang chạy khác mã của đợt hoặc chưa xác định. Không bắt đầu/tiếp tục đo trên mã khác; vẫn có thể nhập dữ liệu lịch sử đúng mã đã chốt.")
    lines += ["", "LỊCH THEO THIẾT KẾ V7.2 (35 + 90 + 35 phút, khoảng một tuần)"]
    lines += [f"- {name} ({time}): {details}" for name,time,details in SCHEDULE]
    lines += ["", "ĐIỀU KIỆN CẦN TỰ ĐỐI CHIẾU (không tự động xác nhận):"]
    lines += [f"[ ] {item}" for item in CHECKLIST]
    lines += ["", "Không nhập tên thật, lớp, ảnh, bài làm hoặc hội thoại. Phiếu này không lưu điểm hay danh tính.",
              "Thiết kế một nhóm đo lặp trước–sau, không có nhóm đối chứng; chỉ mô tả chênh lệch quan sát."]
    return "\n".join(lines) + "\n"

def descriptive_text(report):
    """New teacher-facing report; uses already validated summary, not raw rows.
    Real studies with fewer than 5 matched pairs are not reportable here.
    """
    kind, batch, n, revision = validate_plan(report["kind"], report["batch"], report["planned_n"], report["revision"])
    paired = report["paired_n"]
    if not paired or (kind == "study" and paired < 5):
        return None
    notice = ("DỮ LIỆU GIẢ LẬP – không dùng làm minh chứng hiệu quả học tập"
              if kind == "synthetic" else "DỮ LIỆU THỰC DO GIÁO VIÊN KHAI BÁO – chưa chứng thực độc lập")
    lines = ["TRỢ LÝ GỢI MỞ TOÁN 9 – TỔNG HỢP MÔ TẢ V7.5", notice,
             f"Đợt: {batch}; mã phần mềm cố định: {revision}; nguồn: {kind}.",
             f"Số dự kiến: {n}; có điểm trước: {report['before_n']}; có điểm sau: {report['after_n']}.",
             f"Cặp đủ điểm: {paired}/{n} ({100*paired/n:.1f}%); chỉ có trước: {report['before_only']}; chỉ có sau: {report['after_only']}; chưa có cả hai: {report['neither']}.",
             "Chỉ tính trung bình trên cùng tập cặp đủ điểm; phiếu thiếu không phải điểm 0.",
             f"Trung bình trước: {report['paired_mean_before']:.2f}/15; sau: {report['paired_mean_after']:.2f}/15.",
             f"Chênh lệch trung bình quan sát: {report['paired_mean_delta']:+.2f}/15; trung vị chênh lệch: {report['median_delta']:+.2f}/15.",
             f"Tăng: {report['improved']}; không đổi: {report['unchanged']}; giảm: {report['declined']}.",
             "", "RUBRIC (trung bình 0–3 trên cùng tập cặp):"]
    for key in RUBRIC_KEYS:
        row=report["rubric"][key]
        lines.append(f"- {RUBRIC_LABELS[key]}: {row['Trước']:.2f} → {row['Sau']:.2f}; chênh lệch {row['Chênh lệch']:+.2f}.")
    lines += ["", "GIỚI HẠN: một nhóm đo lặp, không đối chứng; chênh lệch có thể chịu ảnh hưởng của thời gian, độ khó đề, luyện tập và chọn mẫu. Không kết luận quan hệ nhân quả hay đại diện cho mọi học sinh.",
              "Kết quả này không tự xác nhận đồng thuận, quy trình chấm độc lập, tính tương đương đề hoặc chất lượng AI. Chỉ chia sẻ tổng hợp khi được phép; không kèm dữ liệu định danh."]
    return "\n".join(lines) + "\n"
