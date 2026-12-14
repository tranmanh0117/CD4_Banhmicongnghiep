import pandas as pd
import streamlit as st

from db import database as db
from services import master_data as M
from ui import require_role, show_error  # noqa: F401

st.set_page_config(page_title="Dữ liệu nền", layout="wide")
require_role("Quản trị hệ thống")
st.title("M1 Dữ liệu nền")

table = st.selectbox("Bảng dữ liệu", db.MASTER_TABLES, key="m1_table")
df = db.list_rows(table)
st.caption(f"Số dòng hiện có trong `{table}`: {len(df)}")
st.dataframe(df, width="stretch", hide_index=True)

with st.expander("Thêm một dòng"):
    with st.form("them"):
        values = {c: st.text_input(c, key=f"add_{table}_{c}") for c in df.columns}
        if st.form_submit_button("Lưu"):
            data = {k: (v if v != "" else None) for k, v in values.items()}
            if show_error(db.insert_row, table, data) is not None:
                st.success("Đã thêm")
                st.rerun()

with st.expander("Sửa một dòng"):
    if not df.empty:
        key_col = df.columns[0]
        key_val = st.selectbox(
            f"Chọn {key_col} cần sửa",
            df[key_col].astype(str).tolist(),
            key=f"edit_sel_{table}",
        )
        cur_row = df[df[key_col].astype(str) == str(key_val)].iloc[0]
        with st.form("sua"):
            upd_vals = {
                c: st.text_input(
                    c,
                    value="" if pd.isna(cur_row[c]) else str(cur_row[c]),
                    key=f"edit_{table}_{c}",
                )
                for c in df.columns
            }
            if st.form_submit_button("Cập nhật"):
                upd_data = {k: (v if v != "" else None) for k, v in upd_vals.items()}
                if show_error(db.update_row, table, key_col, key_val, upd_data) is not None:
                    st.success("Đã cập nhật")
                    st.rerun()

with st.expander("Xóa một dòng"):
    key_col = df.columns[0]
    key = st.selectbox(
        f"Chọn {key_col}",
        df[key_col].astype(str).tolist() if not df.empty else [],
        key=f"del_{table}",
    )
    if st.button("Xóa", key="btn_del_row") and key:
        if show_error(db.delete_row, table, key_col, key) is not None:
            st.rerun()

st.subheader("Kiểm tra dữ liệu nền")
issues = show_error(M.validate_master_data)
if isinstance(issues, pd.DataFrame):
    if issues.empty:
        st.success("Dữ liệu nền hợp lệ, không phát hiện vấn đề.")
    else:
        st.warning(f"Phát hiện {len(issues)} vấn đề cần rà soát.")
        st.dataframe(issues, width="stretch", hide_index=True)

st.subheader("Tồn kho vật tư")
stock_df = show_error(M.get_stock)
if isinstance(stock_df, pd.DataFrame) and not stock_df.empty:
    n_thieu = int(stock_df["duoi_muc_toi_thieu"].sum())
    chi_xem_thieu = st.checkbox(
        f"Chỉ hiển thị vật tư dưới mức tối thiểu ({n_thieu} mục)",
        value=False,
        key="chk_chi_xem_thieu",
    )
    hien_thi_df = stock_df[stock_df["duoi_muc_toi_thieu"]] if chi_xem_thieu else stock_df
    st.dataframe(hien_thi_df, width="stretch", hide_index=True)