"""Logging ke file + konsol, dan audit trail ke tabel audit.etl_log."""
import logging
from datetime import datetime
import psycopg2
from config import DB, LOG_DIR


def get_logger():
    LOG_DIR.mkdir(exist_ok=True)
    logger = logging.getLogger("etl")
    if logger.handlers:
        return logger
    logger.setLevel(logging.INFO)
    fmt = logging.Formatter("%(asctime)s | %(levelname)-7s | %(message)s", "%Y-%m-%d %H:%M:%S")
    fh = logging.FileHandler(LOG_DIR / f"etl_{datetime.now():%Y%m%d}.log", encoding="utf-8")
    sh = logging.StreamHandler()
    for h in (fh, sh):
        h.setFormatter(fmt)
        logger.addHandler(h)
    return logger


def audit(run_id, step, status, rows=None, message=None):
    """Catat langkah ETL ke audit.etl_log. Koneksi terpisah (autocommit) agar log
    tetap tersimpan walau transaksi utama di-rollback. Kegagalan audit tidak menghentikan ETL."""
    try:
        conn = psycopg2.connect(**DB)
        conn.autocommit = True
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO audit.etl_log (run_id, step, status, row_count, message) VALUES (%s,%s,%s,%s,%s)",
                (run_id, step, status, rows, (message or "")[:1000]),
            )
        conn.close()
    except Exception as exc:  # noqa: BLE001
        get_logger().warning("Audit log gagal ditulis: %s", exc)
