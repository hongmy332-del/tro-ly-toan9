"""Teacher-only V7.1 cohort import. All data lives in the current session."""
import pandas as pd
import streamlit as st

from research_protocol_v71 import cohort_template, inspect_cohort, summary_csv, validate_plan
from research_data_v59 import RUBRIC_LABELS


def cohort_panel(revision):
    st.subheader("V7.1 – Quản lý đợt thực nghiệm")
    st.caption("Một bảng CSV cho cả đợt; giáo viên chấm bài độc lập, lưu tệp ngoại tuyến. "
               "Không nhập tên thật, lớp, bài làm, ảnh hay hội thoại. Không lưu bền vững trên máy chủ.")
    kind = st.radio("Loại dữ liệu", ["synthetic", "study"],
                    format_func=lambda k: "Kiểm thử giả lập" if k == "synthetic" else "Thực nghiệm học sinh",
                    key="v71_kind")
    if kind == "synthetic":
        st.warning("Dữ liệu GIẢ LẬP: không đưa vào báo cáo hiệu quả học tập.")
    else:
        st.warning("Chỉ tiếp tục khi có sự chấp thuận của trường, phụ huynh và học sinh; "
                   "đề A/B tương đương đã được giáo viên duyệt. Không bắt buộc học sinh tham gia.")
    a, b = st.columns(2)
    batch = a.text_input("Mã đợt (không chứa thông tin cá nhân)", value="TEST01" if kind=="synthetic" else "",
                         max_chars=20, key=f"v71_batch_{kind}").strip().upper()
    n = int(b.number_input("Số mã HS dự kiến", min_value=1, max_value=100,
                           value=1 if kind=="synthetic" else 40, step=1, key=f"v71_n_{kind}"))
    revision = st.text_input("Mã phiên bản cố định của đợt", value=revision or "",
                             max_chars=40, key=f"v71_rev_{kind}").strip()
    try:
        validate_plan(kind, batch, n, revision)
    except ValueError as exc:
        st.info(str(exc))
        return
    scope = f"{kind}_{batch}_{n}_{revision}"
    if kind == "study" and not st.checkbox(
        "Tôi đã kiểm tra các điều kiện trên cho đợt này và cam kết chỉ nhập điểm thực, không dùng điểm giả lập",
        key=f"v71_confirm_{scope}"
    ):
        return
    st.caption("Mã HS tự tạo HS01…; mã lẻ làm A trước/B sau, mã chẵn B trước/A sau. "
               "Giữ nguyên mọi dòng và cột; chỉ điền 5 cột điểm, để cả phiếu trống nếu chưa chấm.")
    st.download_button("Tải bảng kế hoạch và chấm điểm CSV", cohort_template(kind,batch,n,revision),
                       f"khkt_v71_{scope}_rubric.csv", mime="text/csv", key=f"v71_template_{scope}")
    up = st.file_uploader("Nhập lại bảng V7.1 đã chấm", type=["csv"], key=f"v71_upload_{scope}")
    if up is None:
        return
    try:
        r = inspect_cohort(up.getvalue(), kind,batch,n,revision)
    except ValueError as exc:
        st.error(str(exc))
        return
    st.success("Tệp đúng cấu trúc, đúng đợt và phân công mẫu đề.")
    a,b,c,d = st.columns(4)
    a.metric("Dự kiến",n)
    b.metric("Có điểm trước",r["before_n"])
    c.metric("Có điểm sau",r["after_n"])
    d.metric("Có đủ cặp",r["paired_n"])
    st.caption(f"Chỉ có trước: {r['before_only']} · Chỉ có sau: {r['after_only']} · "
               f"Chưa có điểm cả hai: {r['neither']}.")
    if r["paired_n"]:
        a,b,c = st.columns(3)
        a.metric("TB trước /15",f"{r['paired_mean_before']:.2f}")
        b.metric("TB sau /15",f"{r['paired_mean_after']:.2f}")
        c.metric("Chênh lệch quan sát",f"{r['paired_mean_delta']:+.2f}")
        st.caption(f"Tăng: {r['improved']} · Không đổi: {r['unchanged']} · Giảm: {r['declined']}.")
        st.dataframe(pd.DataFrame([{"Tiêu chí":RUBRIC_LABELS[k],**v} for k,v in r["rubric"].items()]),
                     hide_index=True,use_container_width=True)
        if kind=="study" and r["paired_n"]<5:
            st.warning("Cỡ mẫu rất nhỏ; không công bố bảng có nguy cơ nhận diện gián tiếp.")
    else:
        st.info("Chưa đủ cặp để tính chênh lệch; không coi dữ liệu thiếu là điểm 0.")
    st.download_button("Xuất tổng hợp đợt (CSV, không mã HS)",summary_csv(r),
                       f"khkt_v71_{scope}_summary.csv",mime="text/csv",key=f"v71_summary_{scope}")
    st.caption("Chỉ là mô tả trên các cặp đủ điểm; không kết luận quan hệ nhân quả. "
               "Mã phiên bản và nguồn điểm do giáo viên xác nhận, không phải chứng thực tự động. "
               "Lưu tệp chấm đã nhập ở nơi được phép trước khi đóng trang.")
