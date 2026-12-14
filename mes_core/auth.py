"""Xác thực mật khẩu theo vai trò cho ứng dụng MES."""
import hashlib
import secrets
import streamlit as st
from db.database import execute, fetch_one

DEFAULT_PASSWORDS = {
    "Quản trị hệ thống": "admin123",
    "Kế hoạch viên": "plan123",
    "Tổ trưởng ca": "shift123",
    "Công nhân vận hành": "work123",
    "Nhân viên QC": "qc123",
    "Quản đốc": "manager123",
}


def ensure_auth_table():
    execute(
        """
        CREATE TABLE IF NOT EXISTS tai_khoan_vai_tro (
            vai_tro TEXT PRIMARY KEY,
            salt TEXT NOT NULL,
            mat_khau_hash TEXT NOT NULL,
            bat_buoc_mat_khau INTEGER NOT NULL DEFAULT 1
        )
        """
    )


def _hash_password(password: str, salt: str) -> str:
    dk = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        120_000,
    )
    return dk.hex()


def seed_default_passwords():
    ensure_auth_table()
    for role, default_pw in DEFAULT_PASSWORDS.items():
        row = fetch_one(
            "SELECT vai_tro FROM tai_khoan_vai_tro WHERE vai_tro = ?",
            (role,),
        )
        if row is None:
            salt = secrets.token_hex(16)
            pw_hash = _hash_password(default_pw, salt)
            execute(
                """
                INSERT INTO tai_khoan_vai_tro (vai_tro, salt, mat_khau_hash, bat_buoc_mat_khau)
                VALUES (?, ?, ?, 1)
                """,
                (role, salt, pw_hash),
            )


def set_role_password(vai_tro: str, mat_khau_moi: str, bat_buoc: bool = True):
    ensure_auth_table()
    if not mat_khau_moi or len(mat_khau_moi.strip()) < 4:
        raise ValueError("Mật khẩu phải có ít nhất 4 ký tự.")
    salt = secrets.token_hex(16)
    pw_hash = _hash_password(mat_khau_moi.strip(), salt)
    execute(
        """
        INSERT INTO tai_khoan_vai_tro (vai_tro, salt, mat_khau_hash, bat_buoc_mat_khau)
        VALUES (?, ?, ?, ?)
        ON CONFLICT(vai_tro) DO UPDATE SET
            salt = excluded.salt,
            mat_khau_hash = excluded.mat_khau_hash,
            bat_buoc_mat_khau = excluded.bat_buoc_mat_khau
        """,
        (vai_tro, salt, pw_hash, 1 if bat_buoc else 0),
    )


def is_role_authenticated(vai_tro: str) -> bool:
    ensure_auth_table()
    seed_default_passwords()
    row = fetch_one(
        "SELECT bat_buoc_mat_khau FROM tai_khoan_vai_tro WHERE vai_tro = ?",
        (vai_tro,),
    )
    if row is None or int(row["bat_buoc_mat_khau"]) == 0:
        return True
    authed_roles = st.session_state.setdefault("authed_roles", set())
    return vai_tro in authed_roles


def verify_role_password(vai_tro: str, password: str) -> bool:
    ensure_auth_table()
    seed_default_passwords()
    row = fetch_one(
        "SELECT salt, mat_khau_hash FROM tai_khoan_vai_tro WHERE vai_tro = ?",
        (vai_tro,),
    )
    if row is None:
        return False
    expected = row["mat_khau_hash"]
    actual = _hash_password(password or "", row["salt"])
    if secrets.compare_digest(expected, actual):
        st.session_state.setdefault("authed_roles", set()).add(vai_tro)
        return True
    return False


def logout_role(vai_tro: str):
    authed_roles = st.session_state.setdefault("authed_roles", set())
    authed_roles.discard(vai_tro)