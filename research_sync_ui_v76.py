"""Streamlit enrollment, acknowledgement, and teacher views, separate from the tutor."""
import pandas as pd
import streamlit as st

from research_sync_v76 import (
    SyncError, config_from_secrets, authorized, access_token, scope_valid, new_state,
    event_row, merge_pending, flush_state, ready_to_advance, fetch_rows, csv_bytes,
    summarize, signed_backup, load_signed_backup, save_rows,
)


def configured_sync(read):
    try:
        return config_from_secrets(read)
    except SyncError as exc:
        st.warning(str(exc))
        return None


def student_choice(code, cfg, carry=None):
    if cfg is None:
        return False, None
    code = code.strip().upper()
    if scope_valid(cfg, carry) and carry["student_code"] == code:
        label = "Đề 1" if carry["task"] == "DE1" else "Đề 2"
        st.success(f"{code} · {label} · Đã xác thực đợt {cfg.batch}.")
        if st.checkbox("Không đồng bộ chỉ số ở lượt học này", key="v76_decline_next"):
            return False, None
        return True, dict(carry)
    with st.expander("Đợt học có lưu chỉ số về máy chủ giáo viên", expanded=True):
        st.caption(f"Đợt {cfg.batch} · " + ("Dữ liệu giả lập" if cfg.kind == "synthetic" else "Học sinh thực nghiệm"))
        requested = st.checkbox("Em đã được thông báo và đồng ý lưu chỉ số học tập bằng mã HS.", key="v76_consent")
        st.caption("Chỉ gửi số lượt, trạng thái, mức hỗ trợ, mã đề và mã phiên bản; không gửi nội dung hội thoại, ảnh hoặc họ tên vào PostgreSQL.")
        if not requested:
            return False, None
        token = st.text_input("Mã truy cập do giáo viên cấp", type="password", key="v76_token", max_chars=20)
        task = st.selectbox("Đề giáo viên giao", ["DE1", "DE2"], format_func=lambda t: "Đề 1" if t == "DE1" else "Đề 2", key="v76_task")
        if not authorized(cfg, code, token):
            st.info("Nhập đúng mã HS và mã truy cập để bật tự lưu.")
            return True, None
        return True, {"batch":cfg.batch, "kind":cfg.kind, "student_code":code, "task":task}


def sync_turn(cfg, ss, lesson, stage, source, meta, revision):
    state = ss.get("v76_sync")
    if not state:
        return
    if not scope_valid(cfg, state.get("scope")):
        state["invalid"] = True
        state["status"] = "error"
        return
    try:
        # Use the authoritative lesson flags from the current tutor session.
        meta = {**meta, "lesson_completed":bool(ss.get("lesson_completed")),
                "session_closed":bool(ss.get("session_closed"))}
        row = event_row(cfg, state["scope"], ss["research_session_key"], ss["turns"],
                        lesson, "concluded" if meta["lesson_completed"] else stage,
                        source, meta, ss.get("use_ai", False), revision)
        state["pending"] = merge_pending(cfg, ss["student_code"], state["pending"], [row])
    except (SyncError, ValueError, TypeError, KeyError):
        state["invalid"] = True
        state["status"] = "error"
        return
    flush_state(cfg, state, ss["research_session_key"])


def student_status(cfg, ss):
    """Return True only after server acknowledged all turns, including closure."""
    state = ss.get("v76_sync")
    if not state:
        return False
    scope = state["scope"]
    st.caption(f"Đợt {scope['batch']} · {scope['student_code']} · {scope['task']}")
    if not scope_valid(cfg, scope):
        st.error("Cấu hình đợt đã thay đổi hoặc mất kết nối cấu hình. Báo giáo viên; chưa thể xác nhận lưu.")
        return False
    if state.get("invalid"):
        st.error("Có lượt chưa kiểm chứng được chỉ số. Báo giáo viên, không xác nhận hoàn thành lưu.")
    elif state.get("pending"):
        st.warning(f"Chưa nhận xác nhận máy chủ cho {len(state['pending'])} lượt. Không bỏ bài hoặc đóng trang.")
        if st.button("Thử đồng bộ lại", key="v76_retry"):
            flush_state(cfg, state, ss["research_session_key"])
            st.rerun()
    elif state.get("status") == "saved":
        st.success(f"Đã lưu {state['acked_turn']}/{ss['turns']} lượt chỉ số về máy chủ giáo viên.")
    else:
        st.info("Tự lưu chỉ số đang bật; sẽ ghi từ lượt trao đổi đầu tiên.")
    if state.get("pending"):
        try:
            st.download_button("Tải chỉ số chờ lưu (tệp dự phòng có xác thực)",
                signed_backup(cfg, ss["student_code"], state["pending"]),
                file_name=f"chi_so_cho_luu_{ss['student_code']}.json", mime="application/json",
                key="v76_backup", on_click="ignore")
        except SyncError:
            st.warning("Không tạo được bản dự phòng; báo giáo viên.")
    return ready_to_advance(state, ss.get("turns", 0), ss.get("lesson_completed", False))


def teacher_panel(read):
    st.subheader("Thống kê máy chủ · V7.6")
    cfg = configured_sync(read)
    if cfg is None:
        st.info("Chưa bật PostgreSQL: ứng dụng chưa thể tự lưu về kho dữ liệu giáo viên. Không lấy dữ liệu thử cũ làm thống kê thực nghiệm.")
        return
    st.caption(f"{cfg.batch} · {'GIẢ LẬP – không phải số liệu học sinh' if cfg.kind == 'synthetic' else 'THỰC NGHIỆM'} · {cfg.n} mã HS / {cfg.n*2} bài dự kiến")
    if st.button("Làm mới thống kê máy chủ", key="v76_refresh", type="primary"):
        st.session_state["v76_teacher_refresh"] = True
    if st.session_state.get("v76_teacher_refresh"):
        try:
            rows = fetch_rows(cfg)
            data = summarize(cfg, rows)
        except SyncError as exc:
            st.error(str(exc))
        else:
            a,b,c,d = st.columns(4)
            a.metric("HS có dữ liệu", f"{data['started']}/{cfg.n}")
            b.metric("Bài hoàn thành", f"{data['completed_pairs']}/{cfg.n*2}")
            c.metric("HS hoàn thành cả 2 đề", f"{data['both']}/{cfg.n}")
            d.metric("Lượt đã lưu", data["event_count"])
            grid = pd.DataFrame(data["grid"])
            st.dataframe(grid, hide_index=True, use_container_width=True)
            if data["duplicate_pairs"]:
                st.warning(f"{data['duplicate_pairs']} cặp HS–đề có nhiều phiên. Rà soát trước khi phân tích.")
            with st.expander("Chi tiết phiên học"):
                st.dataframe(pd.DataFrame(data["detail"]), hide_index=True, use_container_width=True)
            st.download_button("Xuất CSV thống kê HS–đề", grid.to_csv(index=False).encode("utf-8-sig"), "thong_ke_v76.csv", "text/csv", key="v76_grid")
            st.download_button("Xuất CSV chỉ số từng lượt", csv_bytes(cfg, rows), "chi_so_v76.csv", "text/csv", key="v76_events")
    with st.expander("Cấp mã truy cập riêng"):
        st.caption("Chỉ gửi từng mã riêng cho HS tương ứng; không công khai danh sách.")
        if st.checkbox("Hiện mã truy cập (chỉ giáo viên)", key="v76_reveal"):
            st.dataframe(pd.DataFrame([{"Mã HS":c,"Mã truy cập":access_token(cfg,c)} for c in cfg.codes]), hide_index=True)
    with st.expander("Khôi phục chỉ số chờ lưu"):
        st.caption("Chỉ chấp nhận tệp dự phòng do ứng dụng ký và đúng đợt. Không sửa tệp.")
        code = st.selectbox("Mã HS", cfg.codes, key="v76_recover_code")
        f = st.file_uploader("Tệp chỉ số chờ lưu (.json)", type=["json"], key="v76_recover_file")
        if f is not None and st.button("Xác thực và đồng bộ", key="v76_recover"):
            try:
                rows = load_signed_backup(cfg, code, f.getvalue())
                keys = save_rows(cfg, code, rows)
                st.success(f"Đã xác nhận {len(keys)} lượt; không tạo bản ghi trùng.")
            except SyncError as exc:
                st.error(str(exc))
    st.caption("Đây là chỉ số sử dụng, không phải điểm rubric hay kết luận tác động học tập.")
