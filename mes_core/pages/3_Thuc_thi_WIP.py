import pandas as pd
import streamlit as st

from db.database import fetch_one, query_df
from services import execution as X
from simulator import station_sim as S
from ui import require_role, show_error

st.set_page_config(page_title="Thực thi, WIP", layout="wide")
require_role("Tổ trưởng ca", "Công nhân vận hành")
st.header("M3 Theo dõi WIP, truy xuất và M4 Thu thập dữ liệu")

# 1. Chạy mô phỏng các lệnh đã phát
st.subheader("1. Mô phỏng chạy xưởng")
released_count = query_df(
    "SELECT COUNT(*) AS n FROM lenh_san_xuat WHERE trang_thai = 'Đã phát lệnh'"
)["n"].iloc[0]
st.caption(f"Số lệnh đang ở trạng thái 'Đã phát lệnh': **{int(released_count)}**")

col_ts, col_seed, col_btn = st.columns([2, 1, 1])
with col_ts:
    sim_start = st.text_input("Thời điểm bắt đầu", "2026-11-10 06:00:00")
with col_seed:
    seed = st.number_input("Hạt giống (seed)", min_value=0, value=42, step=1)
with col_btn:
    st.write("")
    st.write("")
    if st.button("Chạy mô phỏng"):
        res = show_error(S.simulate_released, sim_start, int(seed))
        if res is not None:
            st.success(
                f"Đã chạy mô phỏng xong (lệnh 'Đã phát lệnh' ban đầu: {int(released_count)})."
            )
            st.rerun()

# 2 & 3. Theo dõi WIP và cập nhật thủ công tại trạm
st.subheader("2. Theo dõi WIP & Cập nhật công đoạn")
wip = X.wip_status()
st.dataframe(wip, width="stretch", hide_index=True)

active_orders = query_df(
    "SELECT ma_lsx FROM lenh_san_xuat WHERE trang_thai IN ('Đã phát lệnh', 'Đang sản xuất') ORDER BY ma_lsx"
)["ma_lsx"].tolist()

if active_orders:
    ma_lsx = st.selectbox("Chọn lệnh sản xuất", active_orders)
    tram_tiep = X.next_station(ma_lsx)
    if tram_tiep:
        sl_vao = X.input_quantity(ma_lsx, tram_tiep)
        st.info(f"Trạm kế tiếp: **{tram_tiep}** — Số lượng đầu vào: **{sl_vao}**")

        # Kiểm tra trạm này đang chạy (có nhật ký chưa kết thúc) hay chưa bắt đầu
        open_log = fetch_one(
            "SELECT * FROM nhat_ky_cong_doan WHERE ma_lsx = ? AND ma_tram = ? AND thoi_diem_ket_thuc IS NULL",
            (ma_lsx, tram_tiep),
        )
        if open_log is None:
            if st.button("Bắt đầu"):
                if show_error(X.start_operation, ma_lsx, tram_tiep) is not None:
                    st.rerun()
        else:
            c1, c2 = st.columns(2)
            with c1:
                so_dat = st.number_input(
                    "Số đạt",
                    min_value=0,
                    max_value=int(sl_vao),
                    value=int(sl_vao),
                    step=1,
                )
            with c2:
                so_loi = st.number_input(
                    "Số lỗi",
                    min_value=0,
                    max_value=int(sl_vao),
                    value=0,
                    step=1,
                )
            if st.button("Kết thúc"):
                if show_error(X.finish_operation, open_log["id"], int(so_dat), int(so_loi)) is not None:
                    st.rerun()

# 4. Hai tab truy xuất: theo lệnh và theo lô vật tư
st.subheader("3. Truy xuất nguồn gốc")
tab1, tab2 = st.tabs(["Truy xuất theo lệnh (Xuôi)", "Truy xuất theo lô vật tư (Ngược)"])

with tab1:
    ds_lsx = query_df("SELECT ma_lsx FROM lenh_san_xuat ORDER BY ma_lsx")["ma_lsx"].tolist()
    if ds_lsx:
        chon_lsx = st.selectbox("Mã lệnh sản xuất", ds_lsx, key="trace_lsx")
        hs = show_error(X.trace_order, chon_lsx)
        if isinstance(hs, dict):
            if "ma_lsx" in hs:
                st.caption(f"Mã lệnh: **{hs['ma_lsx']}**")
            for k, df in hs.items():
                if isinstance(df, pd.DataFrame):
                    st.markdown(f"**{k}**")
                    st.dataframe(df, width="stretch", hide_index=True)

with tab2:
    ds_lo = query_df("SELECT ma_lo FROM lo_vat_tu ORDER BY ma_lo")["ma_lo"].tolist()
    if ds_lo:
        chon_lo = st.selectbox("Mã lô vật tư", ds_lo, key="trace_lo")
        st.dataframe(X.trace_lot(chon_lo), width="stretch", hide_index=True)