from datetime import date

import plotly.express as px
import streamlit as st

from db.database import query_df
from services import planning as P
from ui import require_role, show_error

st.set_page_config(page_title="Điều độ", layout="wide")
require_role("Kế hoạch viên", "Tổ trưởng ca")
st.title("M2 Lệnh sản xuất và điều độ")

# Khối 1: Đơn hàng chờ lập lệnh
st.subheader("1. Đơn hàng chờ lập lệnh")
new = query_df("SELECT * FROM don_hang WHERE trang_thai = 'mới' ORDER BY ngay_giao")
st.dataframe(new, width="stretch", hide_index=True)
if not new.empty and st.button("Tạo lệnh cho tất cả đơn mới"):
    for m in new.ma_dh:
        show_error(P.create_work_order, m)
    st.rerun()

# Khối 2: Lập lịch
st.subheader("2. Lập lịch")
start = st.date_input("Ngày bắt đầu sản xuất", date(2026, 11, 10))
st.dataframe(P.compare_rules(str(start)), width="stretch", hide_index=True)
rule = st.radio(
    "Quy tắc điều độ",
    list(P.RULES),
    format_func=lambda r: f"{r}: {P.RULES[r]}",
    horizontal=True,
)
plan, summ = P.schedule_orders(rule, str(start))
if plan.empty:
    st.info("Không có lệnh cần lập lịch")
else:
    fig = px.timeline(
        plan,
        x_start="bat_dau",
        x_end="ket_thuc",
        y="ma_tram",
        color="ma_lsx",
        category_orders={"ma_tram": ["T1", "T2", "T3", "T4", "T5"]},
    )
    st.plotly_chart(fig, width="stretch")
    st.dataframe(summ, width="stretch", hide_index=True)
    if st.button("Lưu lịch"):
        if show_error(P.save_schedule, plan) is not None:  # chỉ tải lại khi lưu thành công
            st.rerun()

# Khối 3: Phân công và phát lệnh
st.subheader("3. Phân công và phát lệnh")
sched = query_df(
    "SELECT ma_lsx, ma_san_pham, so_luong_ke_hoach, uu_tien, bat_dau_kh FROM lenh_san_xuat"
    " WHERE trang_thai = ? ORDER BY uu_tien",
    (P.DA_LAP_LICH,),
)
st.dataframe(sched, width="stretch", hide_index=True)
if not sched.empty:
    m = st.selectbox("Lệnh", sched.ma_lsx)
    st.dataframe(P.material_requirements(m), width="stretch", hide_index=True)
    ca = st.selectbox("Ca", ["CA1", "CA2"])
    c1, c2 = st.columns(2)
    if c1.button("Tự phân công"):
        if show_error(P.auto_assign, m, ca, str(start)) is not None:
            st.rerun()
    if c2.button("Phát lệnh"):
        if show_error(P.release_order, m) is not None:  # thành công mới tải lại trang
            st.rerun()
    st.dataframe(
        query_df("SELECT * FROM phan_cong WHERE ma_lsx = ?", (m,)),
        width="stretch",
        hide_index=True,
    )