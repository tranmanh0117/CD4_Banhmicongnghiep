from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

from services import equipment as E
from services import kpi as K
from ui import require_role, show_error  # noqa: F401

st.set_page_config(page_title="Dashboard", layout="wide")
require_role("Quản đốc")
st.title("M7 Dashboard KPI")

kpi_data = show_error(K.kpi_summary)
if isinstance(kpi_data, dict):
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Thành phẩm đạt", kpi_data.get("thanh_pham_dat", 0))

    ty_le_loi = kpi_data.get("ty_le_loi")
    c2.metric("Tỷ lệ lỗi", "-" if ty_le_loi is None else f"{ty_le_loi:.1%}")

    ty_le_dung_han = kpi_data.get("ty_le_dung_han")
    c3.metric(
        "Giao đúng hạn",
        "-" if ty_le_dung_han is None else f"{ty_le_dung_han:.0%}",
    )

    lead_time_tb = kpi_data.get("lead_time_tb_phut")
    c4.metric(
        "Lead time TB (giờ)",
        "-" if lead_time_tb is None else f"{lead_time_tb / 60:.1f}",
    )

    lenh_tt = kpi_data.get("lenh_theo_trang_thai") or {}
    if lenh_tt:
        st.subheader("Số lệnh theo trạng thái")
        st.bar_chart(lenh_tt)
    else:
        st.info("Chưa có dữ liệu lệnh sản xuất theo trạng thái.")

tu, den = E.production_window()
if tu and den:
    oee_df = show_error(E.oee_all, tu, den)
    if isinstance(oee_df, pd.DataFrame) and not oee_df.empty:
        st.subheader("OEE theo trạm")
        fig_oee = px.bar(
            oee_df,
            x="ma_tram",
            y="OEE",
            range_y=[0, 1.05],
            title=f"OEE theo trạm ({tu} → {den})",
        )
        st.plotly_chart(fig_oee, width="stretch")
else:
    st.info("Chưa có nhật ký vận hành để tính OEE mặc định.")

st.subheader("Kết quả từng lệnh")
orders_df = show_error(K.order_results)
if isinstance(orders_df, pd.DataFrame):
    st.dataframe(orders_df, width="stretch", hide_index=True)

erp_path = Path("bao_cao_erp.csv")
if st.button("Xuất báo cáo về ERP", key="btn_export_erp"):
    exported = show_error(K.export_erp_report, str(erp_path))
    if exported is not None and erp_path.exists():
        st.session_state["erp_ready_bytes"] = erp_path.read_bytes()
        st.success(f"Đã xuất báo cáo ERP thành công ra `{erp_path}`.")

if st.session_state.get("erp_ready_bytes"):
    st.download_button(
        label="Tải xuống bao_cao_erp.csv",
        data=st.session_state["erp_ready_bytes"],
        file_name="bao_cao_erp.csv",
        mime="text/csv",
        key="dl_bao_cao_erp",
    )