"""Trang tổng quan ứng dụng MES giả định xưởng sản xuất bánh mì công nghiệp."""
import os
import sys
from pathlib import Path
import pandas as pd
import streamlit as st

_ROOT = str(Path(__file__).resolve().parent)
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from db import database as db
from ui import inject_industrial_theme, sidebar

st.set_page_config(
    page_title="MES Bánh mì công nghiệp",
    layout="wide",
    initial_sidebar_state="expanded",
)

sidebar()
inject_industrial_theme()

st.markdown(
    '<div class="mes-badge">ME6182 · DÂY CHUYỀN BÁNH MÌ CÔNG NGHIỆP (T1–T5)</div>',
    unsafe_allow_html=True,
)
st.title("Phần mềm MES giả định: Xưởng sản xuất bánh mì công nghiệp")
st.markdown(
    '<div class="mes-sub">Học phần ME6182 · Chọn vai trò và xác thực ở thanh bên, sau đó mở từng chức năng để vận hành và giám sát.</div>',
    unsafe_allow_html=True,
)

if not os.path.exists(db.db_file()):
    db.reset_db()

try:
    df_log = db.query_df(
        "SELECT COALESCE(SUM(so_luong_dat), 0) AS dat, COALESCE(SUM(so_luong_loi), 0) AS loi FROM nhat_ky_cong_doan"
    )
    dat = int(df_log.iloc[0]["dat"]) if not df_log.empty else 0
    loi = int(df_log.iloc[0]["loi"]) if not df_log.empty else 0
    tong = dat + loi
    ty_le_loi = f"{(loi / tong * 100):.1f}%" if tong > 0 else "0.0%"

    df_lsx = db.query_df("SELECT COUNT(*) AS so_lenh FROM lenh_san_xuat")
    so_lenh = int(df_lsx.iloc[0]["so_lenh"]) if not df_lsx.empty else 0

    c1, c2, c3 = st.columns(3)
    c1.metric("Thành phẩm đạt", f"{dat:,}")
    c2.metric("Tỷ lệ lỗi", ty_le_loi)
    c3.metric("Số lệnh sản xuất", f"{so_lenh:,}")
except Exception as exc:
    st.info(f"Chưa thể tải chỉ số tổng hợp: {exc}")

st.subheader("Danh mục chức năng và vai trò vận hành")
modules_df = pd.DataFrame(
    [
        {"Chức năng": "1. Dữ liệu nền", "Phân hệ": "M1", "Vai trò chính": "Quản trị hệ thống"},
        {"Chức năng": "2. Điều độ sản xuất", "Phân hệ": "M2", "Vai trò chính": "Kế hoạch viên, Tổ trưởng ca"},
        {"Chức năng": "3. Thực thi và theo dõi WIP", "Phân hệ": "M3, M4", "Vai trò chính": "Tổ trưởng ca, Công nhân vận hành"},
        {"Chức năng": "4. Kiểm soát chất lượng", "Phân hệ": "M5", "Vai trò chính": "Nhân viên QC"},
        {"Chức năng": "5. Thiết bị, dừng máy và OEE", "Phân hệ": "M6", "Vai trò chính": "Tổ trưởng ca"},
        {"Chức năng": "6. Bảng điều khiển KPI", "Phân hệ": "M7", "Vai trò chính": "Quản đốc"},
    ]
)
st.table(modules_df)