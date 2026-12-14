"""Thanh công cụ, xác thực vai trò và giao diện điều hành MES công nghiệp."""
import os
import sys
from pathlib import Path
import streamlit as st

_ROOT = str(Path(__file__).resolve().parent)
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from auth import is_role_authenticated, logout_role, verify_role_password
from db import database as db

ROLES = [
    "Quản trị hệ thống",
    "Kế hoạch viên",
    "Tổ trưởng ca",
    "Công nhân vận hành",
    "Nhân viên QC",
    "Quản đốc",
]

ROLE_HINTS = {
    "Quản trị hệ thống": "Quản trị hệ thống (mật khẩu mặc định: admin123)",
    "Kế hoạch viên": "Kế hoạch viên (mật khẩu mặc định: plan123)",
    "Tổ trưởng ca": "Tổ trưởng ca (mật khẩu mặc định: shift123)",
    "Công nhân vận hành": "Công nhân vận hành (mật khẩu mặc định: work123)",
    "Nhân viên QC": "Nhân viên QC (mật khẩu mặc định: qc123)",
    "Quản đốc": "Quản đốc (mật khẩu mặc định: manager123)",
}

INDUSTRIAL_CSS = """
<style>
    /* Nền tổng thể và thanh điều khiển MES */
    [data-testid="stAppViewContainer"] {
        background: radial-gradient(circle at top right, #172230 0%, #0c1117 58%);
        color: #e2e8f0;
    }
    [data-testid="stHeader"] {
        background: transparent;
    }
    .block-container {
        padding-top: 1.5rem;
        padding-bottom: 2.2rem;
    }

    /* Thanh bên kiểu bảng điều khiển nhà máy */
    [data-testid="stSidebar"] {
        background-color: #111720;
        border-right: 1px solid #233142;
    }
    [data-testid="stSidebar"] .block-container {
        padding-top: 1.1rem;
    }
    [data-testid="stSidebar"] [data-testid="stSidebarNav"] a {
        border-radius: 6px;
        margin-bottom: 2px;
        border: 1px solid transparent;
    }
    [data-testid="stSidebar"] [data-testid="stSidebarNav"] a[aria-current="page"] {
        background-color: #192636;
        border-color: #38bdf8;
        color: #f8fafc;
        font-weight: 600;
    }

    /* Thẻ KPI công nghiệp */
    [data-testid="stMetric"] {
        background: linear-gradient(180deg, #16202c 0%, #101720 100%);
        border: 1px solid #263547;
        border-top: 3px solid #38bdf8;
        border-radius: 8px;
        padding: 14px 16px;
        box-shadow: 0 6px 18px rgba(0, 0, 0, 0.28);
    }
    [data-testid="stMetricLabel"] {
        font-size: 0.76rem;
        letter-spacing: 0.05em;
        text-transform: uppercase;
        color: #94a3b8;
    }
    [data-testid="stMetricValue"] {
        font-variant-numeric: tabular-nums;
        font-weight: 700;
        color: #f8fafc;
    }

    /* Nút bấm và nút gửi biểu mẫu */
    .stButton > button, .stFormSubmitButton > button {
        border-radius: 6px;
        border: 1px solid #324459;
        background-color: #182330;
        color: #e2e8f0;
        font-weight: 500;
        transition: all 0.15s ease;
    }
    .stButton > button:hover, .stFormSubmitButton > button:hover {
        border-color: #38bdf8;
        background-color: #1f3042;
        color: #ffffff;
    }

    /* Bảng thông số / phân hệ */
    [data-testid="stTable"] table {
        border-collapse: collapse;
        border: 1px solid #263547;
        border-radius: 8px;
        overflow: hidden;
    }
    [data-testid="stTable"] th {
        background-color: #16202c !important;
        color: #cbd5e1 !important;
        font-size: 0.8rem;
        text-transform: uppercase;
        letter-spacing: 0.04em;
        border-bottom: 1px solid #2d3f54 !important;
    }
    [data-testid="stTable"] td {
        background-color: #101720 !important;
        border-bottom: 1px solid #1d2938 !important;
        font-variant-numeric: tabular-nums;
    }

    /* Huy hiệu và dòng trạng thái */
    .mes-badge {
        display: inline-block;
        padding: 3px 9px;
        border-radius: 4px;
        font-size: 0.74rem;
        font-weight: 600;
        letter-spacing: 0.05em;
        color: #38bdf8;
        background: rgba(56, 189, 248, 0.12);
        border: 1px solid rgba(56, 189, 248, 0.35);
        margin-bottom: 0.45rem;
    }
    .mes-sub {
        color: #94a3b8;
        font-size: 0.92rem;
        margin-bottom: 1.1rem;
    }
    .mes-status-ok {
        padding: 6px 10px;
        border-radius: 6px;
        font-size: 0.82rem;
        color: #34d399;
        background: rgba(16, 185, 129, 0.1);
        border: 1px solid rgba(16, 185, 129, 0.3);
        margin: 6px 0 10px 0;
    }
</style>
"""


def inject_industrial_theme():
    st.markdown(INDUSTRIAL_CSS, unsafe_allow_html=True)


def render_access_hint(chuc_nang: str, *roles: str):
    ds_vai_tro = [ROLE_HINTS.get(r, r) for r in roles]
    st.caption(
        f"Đăng nhập bằng vai trò **{', '.join(ds_vai_tro)}** ở thanh bên để truy cập vào **{chuc_nang}**."
    )


def sidebar():
    inject_industrial_theme()
    st.sidebar.markdown(
        '<div class="mes-badge">DÂY CHUYỀN MES · T1–T5</div>',
        unsafe_allow_html=True,
    )
    st.sidebar.selectbox("Vai trò đăng nhập", ROLES, key="vai_tro")
    role = st.session_state.get("vai_tro")

    if not os.path.exists(db.db_file()):
        db.reset_db()

    if role and not is_role_authenticated(role):
        with st.sidebar.form("form_login_role"):
            st.caption(f"Nhập mật khẩu cho vai trò **{role}**")
            pw = st.text_input("Mật khẩu", type="password", key=f"pw_input_{role}")
            if st.form_submit_button("Đăng nhập"):
                if verify_role_password(role, pw):
                    st.sidebar.success("Đăng nhập thành công")
                    st.rerun()
                else:
                    st.sidebar.error("Sai mật khẩu")
    elif role:
        st.sidebar.markdown(
            f'<div class="mes-status-ok">Đã xác thực: <b>{role}</b></div>',
            unsafe_allow_html=True,
        )
        if st.sidebar.button("Đăng xuất vai trò", key="btn_logout_role"):
            logout_role(role)
            st.rerun()

    if role == "Quản trị hệ thống" and is_role_authenticated(role):
        st.sidebar.divider()
        st.sidebar.caption("Tác vụ hệ thống")
        if st.sidebar.button("Khởi tạo lại cơ sở dữ liệu từ CSV"):
            n = db.reset_db()
            st.sidebar.success(f"Đã nạp {sum(n.values())} dòng vào {len(n)} bảng")


def require_role(*allowed):
    sidebar()
    render_access_hint("chức năng này", *allowed)
    role = st.session_state.get("vai_tro")
    if role and not is_role_authenticated(role):
        st.warning(f"Vui lòng nhập mật khẩu ở thanh bên để đăng nhập vai trò **{role}**.")
        st.stop()
    if role not in allowed and role != "Quản đốc":
        st.warning(
            f"Chức năng này dành cho: **{', '.join(allowed)}**. Hãy đổi vai trò ở thanh bên."
        )
        st.stop()
    return role


def show_error(fn, *args, **kwargs):
    try:
        res = fn(*args, **kwargs)
        return True if res is None else res
    except ValueError as e:
        st.error(str(e))
        return None
    except Exception as e:
        st.error(f"Lỗi dữ liệu: {e}")
        return None