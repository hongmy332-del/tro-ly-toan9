"""Teacher-only V7.5 rendering helpers; no mutation of the cohort plan."""
import streamlit as st
from research_readiness_v75 import plan_counts, preparation_text, descriptive_text, SCHEDULE, CHECKLIST

def readiness_panel(kind, batch, n, revision, deployed, scope):
    with st.expander("V7.5 – Chuẩn bị thực nghiệm và kiểm tra kế hoạch", expanded=False):
        count=plan_counts(kind,batch,n,revision)
        st.write(f"**Phân công dự kiến:** {count['A_before']} mã A trước/B sau · "
                 f"{count['B_before']} mã B trước/A sau · {count['rows']} dòng CSV.")
        st.caption("Phân công theo mã lẻ/chẵn; không phải phân nhóm ngẫu nhiên. Không chỉnh lại số dự kiến sau khi đợt đã bắt đầu.")
        if deployed != revision:
            st.warning("Mã phiên bản của đợt khác mã đang chạy hoặc chưa xác định. Chưa bắt đầu/tiếp tục đo trên mã khác; vẫn có thể nhập dữ liệu lịch sử đúng mã đã chốt.")
        st.write("**Lịch đã thiết kế:** 35 phút đo trước · 3 phiên × 30 phút luyện tập · 35 phút đo sau.")
        for name,time,details in SCHEDULE:
            st.write(f"**{name} ({time}):** {details}")
        st.write("**Điều kiện cần đối chiếu ngoài ứng dụng**")
        for item in CHECKLIST:
            st.write("– "+item)
        st.caption("Phiếu chỉ là kế hoạch, không phải chứng nhận đồng thuận hoặc kết quả thực nghiệm.")
        st.download_button("Tải phiếu chuẩn bị đợt (TXT, không có điểm)",
                           preparation_text(kind,batch,n,revision,deployed),
                           f"khkt_v75_{scope}_preparation.txt", mime="text/plain; charset=utf-8",
                           key=f"v75_preparation_{scope}")

def descriptive_panel(report, scope):
    with st.expander("V7.5 – Báo cáo mô tả và giới hạn", expanded=False):
        n,paired=report["planned_n"],report["paired_n"]
        st.write(f"**Tỷ lệ có đủ cặp:** {paired}/{n} ({100*paired/n:.1f}%).")
        st.caption("Tỷ lệ là mức độ đầy đủ dữ liệu, không phải tỷ lệ học sinh tiến bộ.")
        content=descriptive_text(report)
        if content is None:
            st.info("Chưa có đủ cặp để xuất báo cáo mô tả V7.5 (đợt thật cần ít nhất 5 cặp). Tệp CSV V7.1 vẫn theo quy trình cũ.")
        else:
            if report["kind"]=="synthetic":
                st.warning("Dữ liệu giả lập — không đưa vào báo cáo hiệu quả học tập.")
            st.write("Báo cáo dùng đúng kết quả tổng hợp ở trên, bổ sung trung vị chênh lệch và giới hạn thiết kế. Không chứa mã HS.")
            st.download_button("Tải báo cáo mô tả V7.5 (TXT, không mã HS)", content,
                               f"khkt_v75_{scope}_descriptive.txt", mime="text/plain; charset=utf-8",
                               key=f"v75_descriptive_{scope}")
