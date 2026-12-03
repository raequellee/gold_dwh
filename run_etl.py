"""Orkestrasi ETL: Extract -> Transform -> Load -> Validasi.  Jalankan:  python run_etl.py"""
import sys
import uuid
from config import ANTAM_CSV, WGC_XLSX
from logger import get_logger, audit
import extract
import transform
import load
from validate import run_validation

log = get_logger()


def main():
    run_id = uuid.uuid4().hex[:12]
    log.info("=== ETL start | run_id=%s ===", run_id)
    step = "init_db"
    audit_ready = False
    try:
        load.init_db()
        audit_ready = True
        audit(run_id, "start", "OK")

        step = "extract"
        antam_raw = extract.extract_antam(ANTAM_CSV)
        wgc_raw = extract.extract_wgc(WGC_XLSX)
        log.info("Extract OK | antam=%s baris, wgc=%s baris", len(antam_raw), len(wgc_raw))
        audit(run_id, "extract", "OK", len(antam_raw) + len(wgc_raw))

        step = "transform"
        harian = transform.transform_harga(antam_raw)
        permintaan = transform.transform_permintaan(wgc_raw)
        tren = transform.transform_tren(harian, permintaan)
        transform.validate_clean(antam_raw, harian, permintaan, tren)
        log.info("Transform OK | harian=%s, permintaan=%s, tren=%s", len(harian), len(permintaan), len(tren))
        audit(run_id, "transform", "OK", len(tren), f"harian={len(harian)}, permintaan={len(permintaan)}")

        step = "load"
        conn = load.connect()
        try:   # satu transaksi: gagal di tengah -> rollback, DWH tidak setengah terisi
            st = load.load_staging(conn, antam_raw, wgc_raw, harian, permintaan, tren)
            log.info("Staging OK | %s", st)
            dm = load.load_dimensions(conn, harian)
            log.info("Dimensi OK | %s", dm)
            ft = load.load_facts(conn)
            log.info("Fakta OK | %s", ft)

            step = "validate"
            hasil = run_validation(conn, antam_raw, harian, permintaan, tren)
            gagal = [h for h in hasil if h[1] == "FAIL"]
            for nama, status, detail in hasil:
                log.info("VALIDASI %s | %s | %s", status, nama, detail)
            if gagal:
                raise RuntimeError(f"{len(gagal)} validasi gagal, transaksi dibatalkan")
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()
        audit(run_id, "load+validate", "OK", sum(ft.values()), f"fakta={ft}")
        log.info("=== ETL SELESAI SUKSES | run_id=%s ===", run_id)
        return 0
    except Exception as exc:  # noqa: BLE001
        log.error("ETL GAGAL di tahap '%s': %s", step, exc, exc_info=True)
        if audit_ready:
            audit(run_id, step, "FAILED", None, str(exc))
        return 1


if __name__ == "__main__":
    sys.exit(main())
