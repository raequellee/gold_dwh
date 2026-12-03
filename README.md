# Data Warehouse Harga Emas Antam dan Permintaan Emas WGC

Proyek UAS Kecerdasan Bisnis (Bidang MTI). Studi kasus: Toko Emas Nusantara (fiktif).
Pipeline: **Source (CSV, XLSX) -> Staging (raw, clean) -> Data Warehouse (galaxy schema, 3 fakta + 6 dimensi) -> Dashboard (Power BI)**.

## Struktur
| Path | Fungsi |
|---|---|
| `data/raw/` | Dataset sumber: `Antam_historical_gold_prices.csv` (Kaggle), `GDT-Tables_Q325_EN.xlsx` (WGC, Gold Demand Trends Q3 2025) |
| `extract.py` | Extract CSV (pandas) dan XLSX (openpyxl) |
| `transform.py` | Aturan transform TC/TS/TE/TB dan validasi TV (17 aturan, sesuai dokumen UTS) |
| `load.py` | Load staging, dimensi, fakta (upsert / full refresh) |
| `validate.py` | Validasi Source -> Staging -> DWH (jumlah baris, rekonsiliasi agregat, integritas) |
| `run_etl.py` | Orkestrasi ETL, error handling, audit trail |
| `logger.py` | Logging ke `logs/etl_YYYYMMDD.log` dan tabel `audit.etl_log` |
| `dashboard/` | Dashboard BI (Streamlit + Plotly): `app.py` (halaman), `queries.py` (baca schema dw), `charts.py`, `extras.py` (simulasi, pola musiman, stok), `forecast.py` (proyeksi tren), `insights.py`, `style.py` |
| `jalankan_etl.bat` | Menjalankan ETL otomatis (dipanggil Windows Task Scheduler) |
| `backup.bat` | Backup `pg_dump` database gold_dwh ke folder `backup/` |
| `notebooks/olah_data.ipynb` | Prototipe eksplorasi dan preprocessing; pipeline final ada di `run_etl.py` |
| `sql/01_schema.sql` | DDL schema `staging`, `dw`, `audit` |
| `sql/02_roles.sql` | RBAC (`etl_user` tulis, `analis` baca saja) |
| `sql/03_validasi.sql` | Query validasi manual untuk pgAdmin |

## Cara menjalankan
1. Pasang PostgreSQL 16/17 dan Python 3.10+.
2. `pip install -r requirements.txt`
3. Salin `.env.example` menjadi `.env`, isi `PGPASSWORD`. File `.env` tidak ikut ke GitHub (ada di `.gitignore`).
4. `python run_etl.py` (database `gold_dwh` dan semua tabel dibuat otomatis).
5. Cek hasil: jalankan `sql/03_validasi.sql` di pgAdmin. Hasil ETL yang benar: 5.156 baris mentah -> 4.983 hari -> 63 kuartal; fakta 4.983 / 126 / 63; dimensi 6.067 / 67 / 2 / 2 / 3 / 4.
6. Jalankan dashboard: `streamlit run dashboard/app.py` (otomatis terbuka di browser, alamat `http://localhost:8501`).
7. (Opsional) RBAC: ubah password di `sql/02_roles.sql`, lalu jalankan manual sebagai `postgres`.

## Dashboard
Dashboard (Streamlit + Plotly) membaca langsung dari schema `dw`, bukan dari file mentah. Menu:
- **Ringkasan:** harga emas Antam terakhir dan posisinya pada rentang 1 tahun, KPI, grafik harga per kuartal dengan periode pasar (klik titik untuk drill-down ke harian), komposisi permintaan, hubungan harga dan porsi batangan, serta insight otomatis. Filter: periode pasar dan rentang tahun.
- **Simulasi emas:** hitung nilai emas hari ini dari pembelian sekali atau menabung bulanan pada harga historis.
- **Pola musiman:** heatmap perubahan harga bulanan dan rata-rata per bulan kalender.
- **Proyeksi tren:** perluasan tren (random walk dengan drift pada log rata-rata harga bulanan) dengan uji mundur bergulir. Bukan ramalan.
- **Stok toko:** usulan komposisi batangan dan perhiasan dari modal stok, dengan status kenaikan harga dari data harian terakhir.
- **Detail harian:** harga harian per kuartal.
- **Validasi data** (hanya lewat alamat `?admin=1`): jumlah baris, rekonsiliasi staging dan DWH, audit trail ETL, dan query yang dipakai.

Jalankan: `streamlit run dashboard/app.py` (alamat `http://localhost:8501`).

## Penjadwalan dan backup (Windows)
- **ETL terjadwal:** buka `jalankan_etl.bat`, isi `PY` dengan hasil `where python`, lalu daftarkan di Task Scheduler (Create Basic Task, daily 02:00, Start a program = path `jalankan_etl.bat`). Hasil run tercatat di `logs/scheduler.log` dan tabel `audit.etl_log`.
- **Backup:** jalankan `backup.bat` (atau jadwalkan harian 01:00). Hasil: `backup/gold_dwh_TANGGAL.dump`. Pulihkan dengan `pg_restore` (perintah ada di dalam file).

## Akses untuk responden evaluasi
Dashboard dijalankan di laptop penulis lalu dibuka lewat Cloudflare Tunnel: `cloudflared tunnel --url http://localhost:8501`. Alamat publik sementara akan tercetak di terminal.

## Desain ringkas
- **Grain:** `fact_harga_harian` = 1 hari; `fact_permintaan_kuartalan` = 1 kuartal x 1 jenis produk; `fact_tren_kuartalan` = 1 kuartal.
- **Strategi load:** harga dan permintaan = upsert (angka WGC dapat direvisi); tren = full refresh; dimensi dimuat lebih dulu.
- **Error handling:** retry koneksi DB (3x), validasi file dan kolom sumber, seluruh load dalam satu transaksi (rollback bila gagal atau ada validasi yang FAIL).
- **Logging dan audit trail:** file log harian + `audit.etl_log` (run_id, tahap, status, jumlah baris).
- **Scheduling (Windows):** Task Scheduler jalankan `python run_etl.py` harian 02:00. Di Linux: `0 2 * * * cd /path && python run_etl.py`.
- **Backup:** `pg_dump -U postgres -Fc gold_dwh > backup_YYYYMMDD.dump`; restore dengan `pg_restore`, lalu jalankan ulang ETL dari file arsip.

## Keterbatasan
- Data WGC hanya sampai 2025Q3, sehingga analisis hubungan harga dan permintaan dibatasi 63 kuartal.
- Data Antam dari Kaggle (bukan catatan internal toko); Toko Emas Nusantara bersifat fiktif.
- Permintaan batangan/koin 2019Q3 bernilai negatif (-0,83 ton) dari sumber WGC; dibiarkan apa adanya.