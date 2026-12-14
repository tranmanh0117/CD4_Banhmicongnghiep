"""M7 Báo cáo KPI và xuất báo cáo về ERP."""
import pandas as pd

from db.database import fetch_one, query_df
from services import planning as P
from services.common import minutes_between, to_dt


def order_results():
    """Mỗi lệnh đã xong: thời điểm bắt đầu T1, kết thúc T5, lead time, đúng hạn hay không."""
    df = query_df(
        """
        SELECT l.ma_lsx,
               l.ma_dh,
               d.ma_kh,
               k.ten_kh,
               l.ma_san_pham,
               l.so_luong_ke_hoach,
               l.so_luong_dat,
               l.so_luong_loi,
               d.ngay_giao,
               MIN(CASE WHEN n.ma_tram = (
                   SELECT ma_tram FROM tram ORDER BY thu_tu_tren_day_chuyen ASC LIMIT 1
               ) THEN n.thoi_diem_bat_dau END) AS bat_dau,
               MAX(CASE WHEN n.ma_tram = (
                   SELECT ma_tram FROM tram ORDER BY thu_tu_tren_day_chuyen DESC LIMIT 1
               ) THEN n.thoi_diem_ket_thuc END) AS ket_thuc
        FROM lenh_san_xuat l
        JOIN don_hang d ON d.ma_dh = l.ma_dh
        LEFT JOIN khach_hang k ON k.ma_kh = d.ma_kh
        LEFT JOIN nhat_ky_cong_doan n ON n.ma_lsx = l.ma_lsx
        WHERE l.trang_thai IN (?, ?)
        GROUP BY l.ma_lsx
        ORDER BY l.ma_lsx
        """,
        (P.HOAN_THANH, P.DA_DONG),
    )
    if df.empty:
        return df

    df["lead_time_phut"] = [
        round(minutes_between(a, b), 1) if pd.notna(a) and pd.notna(b) else None
        for a, b in zip(df["bat_dau"], df["ket_thuc"])
    ]
    df["dung_han"] = [
        (
            to_dt(k) <= to_dt(f"{str(g)[:10]} 22:00:00")
            if pd.notna(k) and pd.notna(g)
            else False
        )
        for k, g in zip(df["ket_thuc"], df["ngay_giao"])
    ]
    return df


def kpi_summary():
    """Các chỉ số tổng hợp cho dashboard."""
    by_status = dict(
        query_df(
            "SELECT trang_thai, COUNT(*) AS n FROM lenh_san_xuat GROUP BY trang_thai"
        ).values
    )
    prod = fetch_one(
        """
        SELECT COALESCE(SUM(so_luong_dat), 0) AS dat,
               COALESCE(SUM(so_luong_loi), 0) AS loi
        FROM nhat_ky_cong_doan
        WHERE ma_tram = (
            SELECT ma_tram FROM tram ORDER BY thu_tu_tren_day_chuyen DESC LIMIT 1
        )
        """
    )
    all_loi = fetch_one(
        """
        SELECT COALESCE(SUM(so_luong_loi), 0) AS loi,
               COALESCE(SUM(so_luong_dat + so_luong_loi), 0) AS tong
        FROM nhat_ky_cong_doan
        WHERE thoi_diem_ket_thuc IS NOT NULL
        """
    )
    res = order_results()
    return {
        "lenh_theo_trang_thai": by_status,
        "thanh_pham_dat": int(prod["dat"]),
        "ty_le_loi": round(all_loi["loi"] / all_loi["tong"], 4) if all_loi["tong"] else 0.0,
        "ty_le_dung_han": round(float(res.dung_han.mean()), 4) if not res.empty else None,
        "lead_time_tb_phut": round(float(res.lead_time_phut.mean()), 1) if not res.empty else None,
    }


def export_erp_report(path):
    """Xuất báo cáo sản lượng, tiêu hao về ERP giả lập (CSV UTF-8)."""
    df = order_results()
    use = query_df(
        """
        SELECT g.ma_lsx, l.ma_vat_tu, SUM(g.so_luong) AS tieu_hao
        FROM giao_dich_kho g
        JOIN lo_vat_tu l ON l.ma_lo = g.ma_lo
        WHERE g.loai = 'xuất'
        GROUP BY g.ma_lsx, l.ma_vat_tu
        """
    )
    if not df.empty and not use.empty:
        piv = use.pivot(index="ma_lsx", columns="ma_vat_tu", values="tieu_hao").reset_index()
        df = df.merge(piv, on="ma_lsx", how="left")
    df.to_csv(path, index=False, encoding="utf-8-sig")
    return df