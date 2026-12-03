-- Skema DWH Toko Emas Nusantara (galaxy schema: 3 fakta, 6 dimensi). Aman dijalankan ulang.
CREATE SCHEMA IF NOT EXISTS staging;
CREATE SCHEMA IF NOT EXISTS dw;
CREATE SCHEMA IF NOT EXISTS audit;

-- ===== STAGING (raw + clean) =====
CREATE TABLE IF NOT EXISTS staging.antam_raw (time_ms BIGINT, gold_price BIGINT, date_text TEXT);
CREATE TABLE IF NOT EXISTS staging.wgc_raw (sheet TEXT, label TEXT, nilai_ton DOUBLE PRECISION);
CREATE TABLE IF NOT EXISTS staging.harga_clean (
    tanggal DATE, harga_awal BIGINT, harga_akhir BIGINT, harga_tertinggi BIGINT,
    harga_terendah BIGINT, jumlah_update INT, kuartal VARCHAR(6), kualitas TEXT);
CREATE TABLE IF NOT EXISTS staging.permintaan_clean (
    kuartal VARCHAR(6), jenis_produk TEXT, permintaan_ton DOUBLE PRECISION);
CREATE TABLE IF NOT EXISTS staging.tren_clean (
    kuartal VARCHAR(6), harga_rata2 DOUBLE PRECISION, harga_tertinggi BIGINT, harga_terendah BIGINT,
    jumlah_hari INT, batangan_koin_ton DOUBLE PRECISION, perhiasan_ton DOUBLE PRECISION,
    porsi_batangan_pct DOUBLE PRECISION, harga_naik_qoq_pct DOUBLE PRECISION,
    harga_naik_yoy_pct DOUBLE PRECISION, periode_pasar TEXT, kualitas TEXT);

-- ===== DIMENSI =====
CREATE TABLE IF NOT EXISTS dw.dim_tanggal (
    tanggal_key INT PRIMARY KEY, tanggal DATE NOT NULL UNIQUE, nama_hari VARCHAR(10),
    nama_bulan VARCHAR(12), nomor_bulan SMALLINT, kuartal_label VARCHAR(6), tahun SMALLINT);
CREATE TABLE IF NOT EXISTS dw.dim_kuartal (
    kuartal_key INT PRIMARY KEY, kuartal_label VARCHAR(6) NOT NULL UNIQUE, nomor_kuartal SMALLINT,
    tahun SMALLINT, tanggal_awal DATE, tanggal_akhir DATE);
CREATE TABLE IF NOT EXISTS dw.dim_jenis_produk (
    jenis_produk_key SMALLINT PRIMARY KEY, nama_jenis VARCHAR(30) NOT NULL UNIQUE);
CREATE TABLE IF NOT EXISTS dw.dim_sumber_data (
    sumber_key SMALLINT PRIMARY KEY, nama_sumber VARCHAR(40) NOT NULL UNIQUE, tipe_sumber VARCHAR(10),
    format_file VARCHAR(10), frekuensi VARCHAR(12), satuan VARCHAR(15));
CREATE TABLE IF NOT EXISTS dw.dim_kualitas_data (
    kualitas_key SMALLINT PRIMARY KEY, status_kualitas VARCHAR(40) NOT NULL UNIQUE, keterangan TEXT);
CREATE TABLE IF NOT EXISTS dw.dim_periode_pasar (
    periode_pasar_key SMALLINT PRIMARY KEY, nama_periode VARCHAR(30) NOT NULL UNIQUE,
    kuartal_awal VARCHAR(6), kuartal_akhir VARCHAR(6), keterangan TEXT);

-- ===== FAKTA =====
CREATE TABLE IF NOT EXISTS dw.fact_harga_harian (   -- grain: 1 hari
    harga_harian_key BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    tanggal_key INT NOT NULL REFERENCES dw.dim_tanggal,
    jenis_produk_key SMALLINT NOT NULL REFERENCES dw.dim_jenis_produk,
    sumber_key SMALLINT NOT NULL REFERENCES dw.dim_sumber_data,
    kualitas_key SMALLINT NOT NULL REFERENCES dw.dim_kualitas_data,
    harga_awal BIGINT, harga_akhir BIGINT, harga_tertinggi BIGINT, harga_terendah BIGINT, jumlah_update INT,
    UNIQUE (tanggal_key, jenis_produk_key, sumber_key));
CREATE TABLE IF NOT EXISTS dw.fact_permintaan_kuartalan (   -- grain: 1 kuartal x 1 jenis produk
    permintaan_key BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    kuartal_key INT NOT NULL REFERENCES dw.dim_kuartal,
    jenis_produk_key SMALLINT NOT NULL REFERENCES dw.dim_jenis_produk,
    sumber_key SMALLINT NOT NULL REFERENCES dw.dim_sumber_data,
    kualitas_key SMALLINT NOT NULL REFERENCES dw.dim_kualitas_data,
    permintaan_ton DOUBLE PRECISION,
    UNIQUE (kuartal_key, jenis_produk_key, sumber_key));
CREATE TABLE IF NOT EXISTS dw.fact_tren_kuartalan (   -- grain: 1 kuartal
    tren_key BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    kuartal_key INT NOT NULL REFERENCES dw.dim_kuartal,
    periode_pasar_key SMALLINT NOT NULL REFERENCES dw.dim_periode_pasar,
    kualitas_key SMALLINT NOT NULL REFERENCES dw.dim_kualitas_data,
    harga_rata2 DOUBLE PRECISION, harga_tertinggi BIGINT, harga_terendah BIGINT, jumlah_hari INT,
    perhiasan_ton DOUBLE PRECISION, batangan_koin_ton DOUBLE PRECISION, porsi_batangan_pct DOUBLE PRECISION,
    harga_naik_qoq_pct DOUBLE PRECISION, harga_naik_yoy_pct DOUBLE PRECISION,
    UNIQUE (kuartal_key));

CREATE INDEX IF NOT EXISTS ix_fhh_tanggal ON dw.fact_harga_harian (tanggal_key);
CREATE INDEX IF NOT EXISTS ix_fpk_kuartal ON dw.fact_permintaan_kuartalan (kuartal_key);

-- ===== AUDIT TRAIL =====
CREATE TABLE IF NOT EXISTS audit.etl_log (
    log_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY, run_id TEXT NOT NULL,
    step TEXT NOT NULL, status TEXT NOT NULL, row_count INT, message TEXT,
    logged_at TIMESTAMPTZ NOT NULL DEFAULT now());
