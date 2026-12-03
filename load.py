"""LOAD: staging raw -> staging clean -> dimensi -> fakta (Data Warehouse)."""
import time
import pandas as pd
import psycopg2
from psycopg2.extras import execute_values
from config import DB, SCHEMA_SQL
from logger import get_logger
from transform import PERIODE_PASAR, KUALITAS

log = get_logger()
HARI = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]
BULAN = ["Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli", "Agustus",
         "September", "Oktober", "November", "Desember"]


def connect(retries=3, wait=3, **override):
    """Koneksi ke PostgreSQL dengan retry (error handling)."""
    params = {**DB, **override}
    for i in range(1, retries + 1):
        try:
            return psycopg2.connect(**params)
        except psycopg2.OperationalError as exc:
            log.warning("Koneksi DB gagal (percobaan %s/%s): %s", i, retries, str(exc).strip())
            if i == retries:
                raise
            time.sleep(wait)


def init_db():
    """Buat database (jika belum ada) lalu jalankan schema.sql.
    Di database hosting (mis. Neon) database sudah tersedia dan pembuatan database biasanya tidak diizinkan,
    jadi langkah itu dilewati bila gagal."""
    try:
        conn = connect(retries=1, dbname="postgres")
        conn.autocommit = True
        with conn.cursor() as cur:
            cur.execute("SELECT 1 FROM pg_database WHERE datname=%s", (DB["dbname"],))
            if not cur.fetchone():
                cur.execute(f'CREATE DATABASE "{DB["dbname"]}"')
                log.info("Database %s dibuat", DB["dbname"])
        conn.close()
    except Exception as exc:  # noqa: BLE001
        log.info("Pembuatan database dilewati (%s)", str(exc).strip().splitlines()[0][:90])
    conn = connect()
    with conn, conn.cursor() as cur:
        cur.execute(SCHEMA_SQL.read_text(encoding="utf-8"))
    conn.close()


def _rows(df):
    out = []
    for row in df.itertuples(index=False, name=None):
        out.append(tuple(None if (not isinstance(v, str) and pd.isna(v)) else
                         (v.item() if hasattr(v, "item") else v) for v in row))
    return out


def _insert(cur, table, df, cols):
    execute_values(cur, f"INSERT INTO {table} ({','.join(cols)}) VALUES %s", _rows(df[cols]), page_size=2000)


def load_staging(conn, antam_raw, wgc_raw, harian, permintaan, tren):
    """Kosongkan staging lalu isi raw dan clean. Return jumlah baris per tabel."""
    a = pd.DataFrame({"time_ms": antam_raw["Time (ms)"], "gold_price": antam_raw["Gold Price"],
                      "date_text": antam_raw["Date"].astype(str)})
    counts = {}
    with conn.cursor() as cur:
        cur.execute("TRUNCATE staging.antam_raw, staging.wgc_raw, staging.harga_clean, "
                    "staging.permintaan_clean, staging.tren_clean")
        _insert(cur, "staging.antam_raw", a, list(a.columns))
        _insert(cur, "staging.wgc_raw", wgc_raw, ["sheet", "label", "nilai_ton"])
        _insert(cur, "staging.harga_clean", harian,
                ["tanggal", "harga_awal", "harga_akhir", "harga_tertinggi", "harga_terendah",
                 "jumlah_update", "kuartal", "kualitas"])
        _insert(cur, "staging.permintaan_clean", permintaan, ["kuartal", "jenis_produk", "permintaan_ton"])
        tcols = ["kuartal", "harga_rata2", "harga_tertinggi", "harga_terendah", "jumlah_hari",
                 "batangan_koin_ton", "perhiasan_ton", "porsi_batangan_pct", "harga_naik_qoq_pct",
                 "harga_naik_yoy_pct", "periode_pasar", "kualitas"]
        _insert(cur, "staging.tren_clean", tren, tcols)
        for t in ["antam_raw", "wgc_raw", "harga_clean", "permintaan_clean", "tren_clean"]:
            cur.execute(f"SELECT count(*) FROM staging.{t}")
            counts[t] = cur.fetchone()[0]
    return counts


def load_dimensions(conn, harian):
    """Dimensi dimuat lebih dulu. Statis = DO NOTHING; SCD Type 1 = DO UPDATE (timpa)."""
    d0, d1 = pd.Timestamp(min(harian["tanggal"])), pd.Timestamp(max(harian["tanggal"]))
    tgl = pd.date_range(d0, d1, freq="D")
    dim_tanggal = [(int(d.strftime("%Y%m%d")), d.date(), HARI[d.weekday()], BULAN[d.month - 1],
                    d.month, f"{d.year}Q{(d.month - 1) // 3 + 1}", d.year) for d in tgl]
    kuartal = pd.period_range(d0.to_period("Q"), d1.to_period("Q"), freq="Q")
    dim_kuartal = [(p.year * 10 + p.quarter, f"{p.year}Q{p.quarter}", p.quarter, p.year,
                    p.start_time.date(), p.end_time.date()) for p in kuartal]
    produk = [(1, "Perhiasan"), (2, "Batangan/koin")]
    sumber = [(1, "Antam (Logam Mulia)", "internal", "CSV", "harian", "Rp/gram"),
              (2, "World Gold Council", "eksternal", "XLSX", "kuartalan", "ton")]
    kualitas = [(i + 1, s, k) for i, (s, k) in enumerate(KUALITAS)]
    periode = [(i + 1, n, a, b, k) for i, (n, a, b, k) in enumerate(PERIODE_PASAR)]
    with conn.cursor() as cur:
        def up(table, pk, cols, rows, scd1):
            action = ("DO UPDATE SET " + ",".join(f"{c}=EXCLUDED.{c}" for c in cols if c != pk)) if scd1 else "DO NOTHING"
            execute_values(cur, f"INSERT INTO dw.{table} ({','.join(cols)}) VALUES %s ON CONFLICT ({pk}) {action}",
                           rows, page_size=2000)
        up("dim_tanggal", "tanggal_key", ["tanggal_key", "tanggal", "nama_hari", "nama_bulan", "nomor_bulan",
                                          "kuartal_label", "tahun"], dim_tanggal, False)
        up("dim_kuartal", "kuartal_key", ["kuartal_key", "kuartal_label", "nomor_kuartal", "tahun",
                                          "tanggal_awal", "tanggal_akhir"], dim_kuartal, False)
        up("dim_jenis_produk", "jenis_produk_key", ["jenis_produk_key", "nama_jenis"], produk, True)
        up("dim_sumber_data", "sumber_key", ["sumber_key", "nama_sumber", "tipe_sumber", "format_file",
                                             "frekuensi", "satuan"], sumber, True)
        up("dim_kualitas_data", "kualitas_key", ["kualitas_key", "status_kualitas", "keterangan"], kualitas, False)
        up("dim_periode_pasar", "periode_pasar_key", ["periode_pasar_key", "nama_periode", "kuartal_awal",
                                                      "kuartal_akhir", "keterangan"], periode, True)
        counts = {}
        for t in ["dim_tanggal", "dim_kuartal", "dim_jenis_produk", "dim_sumber_data",
                  "dim_kualitas_data", "dim_periode_pasar"]:
            cur.execute(f"SELECT count(*) FROM dw.{t}")
            counts[t] = cur.fetchone()[0]
    return counts


SQL_FACT_HARGA = """
INSERT INTO dw.fact_harga_harian (tanggal_key, jenis_produk_key, sumber_key, kualitas_key,
    harga_awal, harga_akhir, harga_tertinggi, harga_terendah, jumlah_update)
SELECT dt.tanggal_key, jp.jenis_produk_key, sd.sumber_key, kd.kualitas_key,
       h.harga_awal, h.harga_akhir, h.harga_tertinggi, h.harga_terendah, h.jumlah_update
FROM staging.harga_clean h
JOIN dw.dim_tanggal dt ON dt.tanggal = h.tanggal
JOIN dw.dim_jenis_produk jp ON jp.nama_jenis = 'Batangan/koin'
JOIN dw.dim_sumber_data sd ON sd.nama_sumber = 'Antam (Logam Mulia)'
JOIN dw.dim_kualitas_data kd ON kd.status_kualitas = h.kualitas
ON CONFLICT (tanggal_key, jenis_produk_key, sumber_key) DO UPDATE SET
    kualitas_key = EXCLUDED.kualitas_key, harga_awal = EXCLUDED.harga_awal, harga_akhir = EXCLUDED.harga_akhir,
    harga_tertinggi = EXCLUDED.harga_tertinggi, harga_terendah = EXCLUDED.harga_terendah,
    jumlah_update = EXCLUDED.jumlah_update"""

SQL_FACT_PERMINTAAN = """
INSERT INTO dw.fact_permintaan_kuartalan (kuartal_key, jenis_produk_key, sumber_key, kualitas_key, permintaan_ton)
SELECT dk.kuartal_key, jp.jenis_produk_key, sd.sumber_key, kd.kualitas_key, p.permintaan_ton
FROM staging.permintaan_clean p
JOIN dw.dim_kuartal dk ON dk.kuartal_label = p.kuartal
JOIN dw.dim_jenis_produk jp ON jp.nama_jenis = p.jenis_produk
JOIN dw.dim_sumber_data sd ON sd.nama_sumber = 'World Gold Council'
JOIN dw.dim_kualitas_data kd ON kd.status_kualitas = 'Normal'
ON CONFLICT (kuartal_key, jenis_produk_key, sumber_key) DO UPDATE SET
    permintaan_ton = EXCLUDED.permintaan_ton"""   # angka WGC dapat direvisi -> upsert

SQL_FACT_TREN = """
INSERT INTO dw.fact_tren_kuartalan (kuartal_key, periode_pasar_key, kualitas_key, harga_rata2, harga_tertinggi,
    harga_terendah, jumlah_hari, perhiasan_ton, batangan_koin_ton, porsi_batangan_pct,
    harga_naik_qoq_pct, harga_naik_yoy_pct)
SELECT dk.kuartal_key, pp.periode_pasar_key, kd.kualitas_key, t.harga_rata2, t.harga_tertinggi,
       t.harga_terendah, t.jumlah_hari, t.perhiasan_ton, t.batangan_koin_ton, t.porsi_batangan_pct,
       t.harga_naik_qoq_pct, t.harga_naik_yoy_pct
FROM staging.tren_clean t
JOIN dw.dim_kuartal dk ON dk.kuartal_label = t.kuartal
JOIN dw.dim_periode_pasar pp ON pp.nama_periode = t.periode_pasar
JOIN dw.dim_kualitas_data kd ON kd.status_kualitas = t.kualitas"""


def load_facts(conn):
    """Fakta dimuat dari staging clean. Harga & permintaan = upsert; tren = full refresh."""
    counts = {}
    with conn.cursor() as cur:
        cur.execute(SQL_FACT_HARGA)
        cur.execute(SQL_FACT_PERMINTAAN)
        cur.execute("TRUNCATE dw.fact_tren_kuartalan RESTART IDENTITY")
        cur.execute(SQL_FACT_TREN)
        for t in ["fact_harga_harian", "fact_permintaan_kuartalan", "fact_tren_kuartalan"]:
            cur.execute(f"SELECT count(*) FROM dw.{t}")
            counts[t] = cur.fetchone()[0]
    return counts
