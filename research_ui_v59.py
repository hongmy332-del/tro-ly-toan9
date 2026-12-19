"""Streamlit interfaces for KHKT research evidence: no raw dialogue collection.

Teacher imports CSV exported by learners, manually grades five 0–3 rubrics,
then exports CSV to a teacher-controlled offline folder. Uploaded files
and entered rubrics live only in the current Streamlit browser session.
"""
from __future__ import annotations

import pandas as pd
import streamlit as st

from research_data_v59 import (
    RUBRIC_KEYS, RUBRIC_LABELS, valid_study_code, make_event,
    events_csv, parse_events_csv, summarize_events,
    new_rubric_row, rubric_csv, parse_rubric_csv,
    combine_rubrics, paired_rubric_summary, paired_summary_csv,
)


def student_research_opt_in(code: str) -> bool:
    """Opt-in only. An on-screen checkbox is NOT guardian consent."""
    with st.expander("📊 Nhật ký nghiên cứu ẩn danh (không bắt buộc)", expanded=False):
        st.caption(
            "Nếu bật: chỉ ghi mã HS dạng HS01, mã phiên ngẫu nhiên, Bài 13–17, "
            "trạng thái T1–T3, số lượt, mức hỗ trợ, trạng thái hoàn thành và mã bản triển khai. "
            "KHÔNG ghi đề bài, lời hội thoại, tên thật, ảnh hay ghi âm. "
            "Không tự tải dữ liệu lên GitHub hoặc lưu vào SQLite."
        )
        st.warning(
            "Chỉ dùng thử với dữ liệu giả cho đến khi trường, phụ huynh và học sinh "
            "đã được thông tin và đồng ý theo quy trình được duyệt. "
            "Ô chọn này KHÔNG thay thế sự đồng ý của phụ huynh."
        )
        valid = valid_study_code(code.strip().upper())
        if not valid:
            st.info("Muốn xuất dữ liệu nghiên cứu, hãy dùng mã giả HS01–HS999.")
        choice = st.checkbox(
            "Tôi đồng ý tạo một tệp chỉ số ẩn danh của lượt học này "
            "để có thể tự tải xuống (mặc định tắt).",
            value=False, disabled=not valid, key="v59_local_metadata_optin",
        )
        return bool(choice and valid)


def student_research_download(session: dict) -> None:
    if not session.get("research_enabled"):
        st.caption("Nhật ký nghiên cứu ẩn danh chưa được bật cho lượt học này.")
        return
    if session.get("research_error"):
        st.warning("Nhật ký bị gián đoạn hoặc không hợp lệ; không xuất làm minh chứng. Hãy bắt đầu phiên thử mới.")
        return
    rows = session.get("research_events", [])
    if not rows:
        st.info("Nhật ký nghiên cứu chưa có lượt phản hồi để xuất.")
        return
    st.caption(
        "Chỉ xuất các chỉ số theo T1–T3, không có nội dung đề hoặc lời chat. "
        "Dữ liệu ở bộ nhớ phiên; hãy tải và lưu an toàn nếu cần minh chứng. "
        "Đây không phải điểm đánh giá học sinh."
    )
    st.download_button(
        "⬇️ Tải nhật ký chỉ số ẩn danh (CSV)",
        data=events_csv(rows),
        file_name=(
            f"khkt_v70_{session['student_code']}_"
            f"{session['research_session_key']}.csv"
        ),
        mime="text/csv",
        key=f"v59_research_export_{session['research_session_key']}",
    )


def teacher_research_panel() -> None:
    mode = st.radio("Khu vực minh chứng", ["V7.1 – Đợt thực nghiệm", "V7.0 – Kiểm tra tệp cũ"],
                    key="v71_teacher_panel_mode")
    if mode == "V7.1 – Đợt thực nghiệm":
        from research_protocol_ui_v71 import cohort_panel
        from release_info import deployed_revision
        cohort_panel(deployed_revision())
        return
    st.warning("Khu vực V7.0 dùng đối chiếu tệp cũ; không trộn dữ liệu giả lập với dữ liệu thực.")
    st.subheader("📊 Nghiên cứu KHKT – minh chứng T1–T3 (ẩn danh)")
    st.info(
        "Chỉ nhập các tệp CSV chỉ số ẩn danh. Không nhập tên, lớp, "
        "ảnh, bài làm hoặc bản hội thoại đầy đủ. Dữ liệu được xử lý trong "
        "phiên làm việc và **không có kho lưu trữ bền vững trên Streamlit Cloud**."
    )
    st.markdown("#### 1. Tổng hợp lượt học")
    uploaded_events = st.file_uploader(
        "Nhập CSV nhật ký chỉ số (có thể chọn nhiều tệp)",
        type=["csv"],
        accept_multiple_files=True,
        key="v59_research_events_import",
    )
    events = []
    try:
        for file in uploaded_events or []:
            events.extend(parse_events_csv(file.getvalue()))
        if events:
            summary = summarize_events(events)
            a, b, c, d = st.columns(4)
            a.metric("Mã học sinh", summary["codes"])
            b.metric("Lượt học", summary["sessions"])
            c.metric("Lượt phản hồi được ghi", summary["turns"])
            d.metric("Lượt can thiệp bảo vệ", summary["guard_turns"])
            st.caption(
                f"Phiên có xác nhận hoàn thành: {summary['sessions_completed']}; "
                f"lượt T1: {summary['stage_counts']['exploring']}, "
                f"T2: {summary['stage_counts']['concluded']}, "
                f"T3: {summary['stage_counts']['writing']}."
            )
            st.caption("Phiên bản ghi nhận: " + " · ".join(
                f"{rev}: {n} lượt" for rev,n in summary["revision_counts"].items()
            ))
            if "unknown" in summary["revision_counts"] or len(summary["revision_counts"]) > 1:
                st.warning("Có dữ liệu thiếu mã phiên bản hoặc từ nhiều phiên bản. Không gộp để đánh giá một phiên bản cố định; hãy lọc tệp theo đợt nghiên cứu.")
            if summary["mixed_revision_sessions"]:
                st.warning("Có phiên học trải qua nhiều mã triển khai; cần loại khỏi phân tích theo phiên bản cố định hoặc ghi nhận riêng.")
            st.warning(
                "Số lượt và số lần can thiệp chỉ mô tả quá trình sử dụng, "
                "không phải độ chính xác toán học hay kết quả học tập."
            )
        else:
            st.caption("Chưa nhập CSV. Học sinh có thể tải tệp chỉ số sau mỗi lượt học.")
    except ValueError as exc:
        st.error(f"Tệp nhật ký nghiên cứu không hợp lệ: {exc}")

    st.divider()
    st.markdown("#### 2. Rubric giáo viên chấm trước và sau (0–3 điểm/mục)")
    st.caption(
        "Giáo viên chấm bài làm độc lập theo cùng tiêu chí. "
        "Năm mục là: hiểu đề, chọn hướng, lập luận, tự sửa sai, trình bày. "
        "Gemini không chấm và không tự điền điểm."
    )
    st.download_button(
        "⬇️ Tải mẫu CSV rubric (chỉ có tiêu đề)",
        data=rubric_csv([]),
        file_name="mau_khkt_v59_rubric.csv",
        mime="text/csv",
        key="v59_rubric_template",
    )
    rubric_files = st.file_uploader(
        "Nhập CSV rubric đã chấm trước đó (tùy chọn)",
        type=["csv"], accept_multiple_files=True,
        key="v59_rubric_import",
    )
    if "v59_manual_rubrics" not in st.session_state:
        st.session_state["v59_manual_rubrics"] = []
    with st.form("v59_teacher_rubric_form", clear_on_submit=False):
        st.markdown("**Nhập một phiếu đánh giá đã đối chiếu bài làm**")
        col1, col2, col3 = st.columns(3)
        code = col1.text_input("Mã HS", value="HS01", max_chars=5)
        phase = col2.selectbox("Thời điểm", ["Trước", "Sau"])
        form = col3.selectbox("Mẫu đề đối chiếu", ["A", "B"])
        grades = {}
        grade_columns = st.columns(3)
        for i, key in enumerate(RUBRIC_KEYS):
            grades[key] = grade_columns[i % 3].selectbox(
                RUBRIC_LABELS[key], [0, 1, 2, 3],
                key=f"v59_grade_{key}",
            )
        st.caption(
            "0: chưa thể hiện; 1: cần hỗ trợ nhiều; 2: đúng phần lớn nhưng "
            "còn thiếu căn cứ; 3: tự thực hiện đầy đủ, có căn cứ. "
            "Áp dụng theo mô tả chi tiết của từng tiêu chí trong tài liệu."
        )
        submitted = st.form_submit_button("Lưu phiếu trong phiên này")
    if submitted:
        try:
            record = new_rubric_row(code.strip().upper(), phase, form, grades)
            st.session_state["v59_manual_rubrics"] = combine_rubrics(
                st.session_state["v59_manual_rubrics"], [record]
            )
        except (ValueError, KeyError) as exc:
            st.error(f"Không thể lưu phiếu: {exc}")
        else:
            st.success(
                "Đã ghi vào bộ nhớ phiên. Cần tải CSV để giữ dữ liệu sau khi rời trang."
            )

    imported = []
    try:
        for file in rubric_files or []:
            imported.extend(parse_rubric_csv(file.getvalue()))
        all_rubrics = combine_rubrics(
            imported, st.session_state["v59_manual_rubrics"]
        )
    except ValueError as exc:
        st.error(f"Rubric trùng/mâu thuẫn hoặc sai mẫu: {exc}")
        return

    if not all_rubrics:
        st.caption("Chưa có phiếu đánh giá. Có thể nhập điểm hoặc tải bảng đã chấm.")
        return
    st.dataframe(
        pd.DataFrame(all_rubrics).rename(columns=RUBRIC_LABELS),
        hide_index=True, use_container_width=True,
    )
    st.download_button(
        "⬇️ Xuất bộ điểm rubric ẩn danh (CSV)",
        rubric_csv(all_rubrics),
        "khkt_v59_rubric_da_cham.csv",
        mime="text/csv",
        key="v59_rubric_export",
    )
    paired = paired_rubric_summary(all_rubrics)
    if paired["matched_count"] == 0:
        st.info(
            "Chưa có mã HS với cả hai phiếu Trước và Sau. "
            "Không tạo số liệu tiến bộ khi thiếu cặp đo."
        )
        return
    st.markdown("#### 3. Đối chiếu mô tả trước–sau")
    st.metric("Số cặp đánh giá hợp lệ", paired["matched_count"])
    if paired["unpaired_count"]:
        st.caption(
            f"{paired['unpaired_count']} mã HS chưa đủ cặp, "
            "không đưa vào biểu đồ so sánh."
        )
    chart_rows = [{
        "Tiêu chí": RUBRIC_LABELS[key],
        "Trước": paired["metrics"][key]["Trước"],
        "Sau": paired["metrics"][key]["Sau"],
    } for key in RUBRIC_KEYS]
    # A comparison must use adjacent bars. Streamlit's default stack=None
    # can ADD Trước+Sau (for example 1+2=3), which is misleading because
    # these are separate observations rather than additive components.
    st.bar_chart(
        pd.DataFrame(chart_rows).set_index("Tiêu chí"),
        stack=False,
        sort=False,
        y_label="Điểm trung bình mỗi tiêu chí (0–3)",
    )
    # Teacher-facing totals computed from means of matched pairs only.
    # Scores are descriptive, not causal estimates of intervention efficacy.
    before = paired["total_before"]
    after = paired["total_after"]
    if paired["same_form_pairs"]:
        st.warning(f"{paired['same_form_pairs']} cặp dùng cùng mẫu đề trước–sau; lưu ý hiệu ứng luyện tập khi diễn giải.")
    tot_pre, tot_post, tot_delta = st.columns(3)
    tot_pre.metric("Tổng điểm TB Trước /15", f"{before:.2f}")
    tot_post.metric("Tổng điểm TB Sau /15", f"{after:.2f}")
    tot_delta.metric("Chênh lệch quan sát", f"{after-before:+.2f}")
    st.download_button(
        "⬇️ Xuất số liệu tổng hợp trước–sau (CSV, không có mã HS)",
        paired_summary_csv(paired),
        "khkt_v59_tong_hop_truoc_sau.csv",
        mime="text/csv", key="v59_summary_export",
    )
    st.caption(
        "Giá trị trung bình trên thang 0–3, chỉ dựa vào những mã có đủ hai lần chấm. "
        "Chênh lệch quan sát được không chứng minh chatbot gây ra tiến bộ; "
        "cần đề trước/sau tương đương, đối chiếu bài làm và thiết kế nghiên cứu phù hợp."
    )

