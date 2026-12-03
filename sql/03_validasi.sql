-- Query validasi manual (jalankan di pgAdmin > Query Tool pada database gold_dwh)
-- 1. Jumlah baris tiap tabel
SELECT 'dim_tanggal' t, count(*) FROM dw.dim_tanggal UNION ALL
SELECT 'dim_kuartal', count(*) FROM dw.dim_kuartal UNION ALL
SELECT 'fact_harga_harian', count(*) FROM dw.fact_harga_harian UNION ALL
SELECT 'fact_permintaan_kuartalan', count(*) FROM dw.fact_permintaan_kuartalan UNION ALL
SELECT 'fact_tren_kuartalan', count(*) FROM dw.fact_tren_kuartalan;
-- 2. Rekonsiliasi staging clean vs fakta (selisih harus 0)
SELECT (SELECT count(*) FROM staging.harga_clean) - (SELECT count(*) FROM dw.fact_harga_harian) AS selisih_harga,
       (SELECT count(*) FROM staging.permintaan_clean) - (SELECT count(*) FROM dw.fact_permintaan_kuartalan) AS selisih_permintaan,
       (SELECT count(*) FROM staging.tren_clean) - (SELECT count(*) FROM dw.fact_tren_kuartalan) AS selisih_tren;
-- 3. Contoh angka dashboard yang dapat ditelusuri: harga rata-rata & porsi batangan per periode pasar
SELECT p.nama_periode, round(avg(f.harga_rata2)) AS rata2_harga, round(avg(f.porsi_batangan_pct)::numeric,1) AS rata2_porsi
FROM dw.fact_tren_kuartalan f JOIN dw.dim_periode_pasar p USING (periode_pasar_key)
GROUP BY p.nama_periode, p.periode_pasar_key ORDER BY p.periode_pasar_key;
-- 4. Riwayat run ETL (audit trail)
SELECT run_id, step, status, row_count, logged_at FROM audit.etl_log ORDER BY log_id DESC LIMIT 20;
