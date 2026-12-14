import pandas as pd
import plotly.express as px
import streamlit as st

from db.database import query_df
from services import equipment as E
from ui import require_role, show_error  # noqa: F401

st.set_page_config(page_title="Thiết bị, OEE", layout="wide")
require_role("Tổ trưởng ca")
st.title("M6 Thiết bị, dừng máy và OEE")

equip_df = query_df("SELECT ma_tb, ten_tb, ma_tram FROM thiet_bi ORDER BY ma_tb")
reason_df = query_df(
    "SELECT ma_nguyen_nhan, ten, nhom, anh_huong_oee FROM nguyen_nhan_dung ORDER BY ma_nguyen_nhan"
)
lsx_df = query_df("SELECT ma_lsx FROM lenh_san_xuat ORDER BY ma_lsx")
tram_df = query_df("SELECT ma_tram, ten_tram FROM tram ORDER BY thu_tu_tren_day_chuyen")

with st.expander("Ghi dừng máy", expanded=False):
    with st.form("form_ghi_dung_may"):
        ma_tb = st.selectbox(
            "Thiết bị",
            equip_df["ma_tb"].tolist() if not equip_df.empty else [],
            format_func=lambda x: (
                f"{x} - {equip_df.loc[equip_df.ma_tb == x, 'ten_tb'].iloc[0]}"
                if not equip_df.empty
                else x
            ),
            key="oee_ma_tb",
        )
        ma_nn = st.selectbox(
            "Nguyên nhân dừng",
            reason_df["ma_nguyen_nhan"].tolist() if not reason_df.empty else [],
            format_func=lambda x: (
                f"{x} - {reason_df.loc[reason_df.ma_nguyen_nhan == x, 'ten'].iloc[0]}"
                if not reason_df.empty
                else x
            ),
            key="oee_ma_nn",
        )
        lsx_options = ["(Không gắn lệnh)"] + (
            lsx_df["ma_lsx"].tolist() if not lsx_df.empty else []
        )
        ma_lsx_chon = st.selectbox("Lệnh sản xuất (tùy chọn)", lsx_options, key="oee_ma_lsx")
        bat_dau = st.text_input(
            "Thời điểm bắt đầu (YYYY-MM-DD HH:MM:SS)",
            "2026-11-10 07:00:00",
            key="oee_bat_dau",
        )
        ket_thuc = st.text_input(
            "Thời điểm kết thúc (YYYY-MM-DD HH:MM:SS)",
            "2026-11-10 07:30:00",
            key="oee_ket_thuc",
        )
        ghi_chu = st.text_input("Ghi chú", "", key="oee_ghi_chu")

        if st.form_submit_button("Lưu lần dừng máy"):
            res = show_error(
                E.record_downtime,
                ma_tb,
                bat_dau.strip(),
                ket_thuc.strip(),
                ma_nn,
                None if ma_lsx_chon == "(Không gắn lệnh)" else ma_lsx_chon,
                ghi_chu.strip() or None,
            )
            if res is not None:
                st.success("Đã lưu lần dừng máy.")
                st.rerun()

win_tu, win_den = E.production_window()
if "oee_tu" not in st.session_state:
    st.session_state["oee_tu"] = win_tu or "2026-11-10 06:00:00"
if "oee_den" not in st.session_state:
    st.session_state["oee_den"] = win_den or "2026-11-12 22:14:33"

c_sel, c_btn1, c_btn2 = st.columns([2, 1.5, 1.5])
tram_chon = c_sel.selectbox(
    "Chọn trạm để lấy khoảng vận hành thực tế",
    tram_df["ma_tram"].tolist() if not tram_df.empty else [],
    format_func=lambda m: (
        f"{m} - {tram_df.loc[tram_df.ma_tram == m, 'ten_tram'].iloc[0]}"
        if not tram_df.empty
        else m
    ),
    key="oee_tram_window",
)
if c_btn1.button("Khoảng thực của trạm", key="btn_tram_win"):
    w = query_df(
        """SELECT MIN(thoi_diem_bat_dau) AS tu, MAX(thoi_diem_ket_thuc) AS den
           FROM nhat_ky_cong_doan
           WHERE ma_tram = ? AND thoi_diem_ket_thuc IS NOT NULL""",
        (tram_chon,),
    )
    if not w.empty and pd.notna(w["tu"].iloc[0]) and pd.notna(w["den"].iloc[0]):
        st.session_state["oee_tu"] = str(w["tu"].iloc[0])
        st.session_state["oee_den"] = str(w["den"].iloc[0])
        st.rerun()
    else:
        st.warning(f"Trạm {tram_chon} chưa có nhật ký công đoạn hoàn tất.")

if c_btn2.button("Khoảng toàn dây chuyền", key="btn_all_win"):
    w_tu, w_den = E.production_window()
    if w_tu and w_den:
        st.session_state["oee_tu"] = w_tu
        st.session_state["oee_den"] = w_den
        st.rerun()

c_tu, c_den = st.columns(2)
tu = c_tu.text_input("Từ thời điểm (YYYY-MM-DD HH:MM:SS)", key="oee_tu")
den = c_den.text_input("Đến thời điểm (YYYY-MM-DD HH:MM:SS)", key="oee_den")

oee_df = show_error(E.oee_all, tu.strip(), den.strip())
if isinstance(oee_df, pd.DataFrame) and not oee_df.empty:
    long_df = oee_df.melt(
        id_vars="ma_tram",
        value_vars=["A", "P", "Q", "OEE"],
        var_name="chi_so",
        value_name="gia_tri",
    )
    fig = px.bar(
        long_df,
        x="ma_tram",
        y="gia_tri",
        color="chi_so",
        barmode="group",
        range_y=[0, 1.05],
        title="A, P, Q và OEE theo trạm",
    )
    st.plotly_chart(fig, width="stretch")
    st.dataframe(oee_df, width="stretch", hide_index=True)
else:
    st.info("Chưa có dữ liệu OEE cho khoảng thời gian đã chọn.")

st.subheader("Thời gian dừng theo trạm và nguyên nhân")
dm_df = show_error(E.downtime_summary)
if isinstance(dm_df, pd.DataFrame):
    st.dataframe(dm_df, width="stretch", hide_index=True)