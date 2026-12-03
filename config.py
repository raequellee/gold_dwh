"""Konfigurasi terpusat. Credential dibaca dari .env (lokal) atau Streamlit secrets (Streamlit Cloud); tidak pernah ditulis di kode."""
import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


def _get(name, default=""):
    """Urutan: environment/.env, lalu Streamlit secrets (saat dijalankan di Streamlit Cloud)."""
    val = os.getenv(name)
    if val not in (None, ""):
        return val
    try:
        import streamlit as st
        if name in st.secrets:
            return str(st.secrets[name])
    except Exception:  # noqa: BLE001  (tidak ada streamlit/secrets: pakai default)
        pass
    return default


DB = {
    "host": _get("PGHOST", "localhost"),
    "port": int(_get("PGPORT", "5432")),
    "dbname": _get("PGDATABASE", "gold_dwh"),
    "user": _get("PGUSER", "postgres"),
    "password": _get("PGPASSWORD", ""),
}
if _get("PGSSLMODE"):          # database hosting (mis. Neon) mewajibkan SSL: PGSSLMODE=require
    DB["sslmode"] = _get("PGSSLMODE")

ANTAM_CSV = Path(os.getenv("ANTAM_CSV", BASE_DIR / "data" / "raw" / "Antam_historical_gold_prices.csv"))
WGC_XLSX = Path(os.getenv("WGC_XLSX", BASE_DIR / "data" / "raw" / "GDT-Tables_Q325_EN.xlsx"))
SCHEMA_SQL = BASE_DIR / "sql" / "01_schema.sql"
LOG_DIR = BASE_DIR / "logs"

# Lokasi data pada file WGC (sesuai desain UTS)
WGC_SHEETS = {"Jewellery": "Perhiasan", "Bar and Coin": "Batangan/koin"}
WGC_HEADER_ROW = 5
WGC_COUNTRY = "Indonesia"
EXPECTED_QUARTERS = 63
