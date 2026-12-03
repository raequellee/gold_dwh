"""Akses data dashboard: HANYA membaca schema dw (dan log audit bila role mengizinkan)."""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd
import psycopg2
import streamlit as st
from config import DB

# Dashboard sebaiknya memakai role read-only (analis). Bila tidak diisi, memakai kredensial ETL.
DB_DASH = {**DB,
           "user": os.getenv("DASH_PGUSER", DB["user"]),
           "password": os.getenv("DASH_PGPASSWORD", DB["password"])}

SQL_TREN = """
SELECT k.kuartal_key, k.kuartal_label, k.tahun, k.nomor_kuartal, k.tanggal_awal,
       p.nama_periode, p.periode_pasar_key,
       f.harga_rata2, f.harga_tertinggi, f.harga_terendah, f.jumlah_hari,
       f.perhiasan_ton, f.batangan_koin_ton, f.porsi_batangan_pct,
       f.harga_naik_qoq_pct, f.harga_naik_yoy_pct
FROM dw.fact_tren_kuartalan f
JOIN dw.dim_kuartal k USING (kuartal_key)
JOIN dw.dim_periode_pasar p USING (periode_pasar_key)
ORDER BY k.kuartal_key"""

SQL_HARIAN = """
SELECT d.tanggal, d.tahun, d.kuartal_label,
       f.harga_awal, f.harga_akhir, f.harga_tertinggi, f.harga_terendah, f.jumlah_update,
       q.status_kualitas
FROM dw.fact_harga_harian f
JOIN dw.dim_tanggal d USING (tanggal_key)
JOIN dw.dim_kualitas_data q USING (kualitas_key)
ORDER BY d.tanggal"""

SQL_COUNTS = """
SELECT 'dim_tanggal' AS tabel, count(*) AS baris FROM dw.dim_tanggal UNION ALL
SELECT 'dim_kuartal', count(*) FROM dw.dim_kuartal UNION ALL
SELECT 'dim_jenis_produk', count(*) FROM dw.dim_jenis_produk UNION ALL
SELECT 'dim_sumber_data', count(*) FROM dw.dim_sumber_data UNION ALL
SELECT 'dim_kualitas_data', count(*) FROM dw.dim_kualitas_data UNION ALL
SELECT 'dim_periode_pasar', count(*) FROM dw.dim_periode_pasar UNION ALL
SELECT 'fact_harga_harian', count(*) FROM dw.fact_harga_harian UNION ALL
SELECT 'fact_permintaan_kuartalan', count(*) FROM dw.fact_permintaan_kuartalan UNION ALL
SELECT 'fact_tren_kuartalan', count(*) FROM dw.fact_tren_kuartalan"""

SQL_STAGING = """
SELECT 'harga_clean' AS tabel, count(*) AS baris FROM staging.harga_clean UNION ALL
SELECT 'permintaan_clean', count(*) FROM staging.permintaan_clean UNION ALL
SELECT 'tren_clean', count(*) FROM staging.tren_clean"""

SQL_AUDIT = """
SELECT run_id, step, status, row_count, logged_at
FROM audit.etl_log ORDER BY log_id DESC LIMIT 8"""


def _query(sql):
    conn = psycopg2.connect(**DB_DASH, connect_timeout=15)
    try:
        with conn.cursor() as cur:
            cur.execute(sql)
            cols = [c[0] for c in cur.description]
            rows = cur.fetchall()
    finally:
        conn.close()
    return pd.DataFrame(rows, columns=cols)


@st.cache_data(ttl=600, show_spinner=False)
def load_tren():
    df = _query(SQL_TREN)
    df["tanggal_awal"] = pd.to_datetime(df["tanggal_awal"])
    return df


@st.cache_data(ttl=600, show_spinner=False)
def load_harian():
    df = _query(SQL_HARIAN)
    df["tanggal"] = pd.to_datetime(df["tanggal"])
    return df


@st.cache_data(ttl=600, show_spinner=False)
def load_counts():
    return _query(SQL_COUNTS)


@st.cache_data(ttl=600, show_spinner=False)
def load_optional(kind):
    """Staging/audit boleh gagal dibaca bila role dashboard dibatasi (least privilege)."""
    try:
        return _query(SQL_STAGING if kind == "staging" else SQL_AUDIT)
    except Exception:  # noqa: BLE001
        return None
