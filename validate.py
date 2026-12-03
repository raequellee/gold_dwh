"""VALIDASI Source -> Staging -> DWH. Mengembalikan daftar (nama_cek, hasil, detail)."""
import math
import pandas as pd


def _one(cur, sql):
    cur.execute(sql)
    return cur.fetchone()[0]


def run_validation(conn, antam_raw, harian, permintaan, tren):
    checks = []

    def add(name, ok, detail):
        checks.append((name, "PASS" if ok else "FAIL", detail))

    with conn.cursor() as cur:
        # 1. Jumlah baris: sumber -> staging -> DWH
        n = _one(cur, "SELECT count(*) FROM staging.antam_raw")
        add("Baris sumber Antam = staging raw", n == len(antam_raw), f"sumber={len(antam_raw)}, staging={n}")
        n = _one(cur, "SELECT count(*) FROM dw.fact_harga_harian")
        add("Fakta harga harian = hasil transform", n == len(harian), f"transform={len(harian)}, dwh={n}")
        n = _one(cur, "SELECT count(*) FROM dw.fact_permintaan_kuartalan")
        add("Fakta permintaan = hasil transform", n == len(permintaan), f"transform={len(permintaan)}, dwh={n}")
        n = _one(cur, "SELECT count(*) FROM dw.fact_tren_kuartalan")
        add("Fakta tren = hasil transform", n == len(tren), f"transform={len(tren)}, dwh={n}")

        # 2. Rekonsiliasi agregat
        s = _one(cur, "SELECT sum(harga_akhir) FROM dw.fact_harga_harian")
        add("Total harga akhir harian cocok", s == int(harian["harga_akhir"].sum()),
            f"dwh={s}, sumber={int(harian['harga_akhir'].sum())}")
        s = _one(cur, "SELECT sum(permintaan_ton) FROM dw.fact_permintaan_kuartalan")
        add("Total permintaan (ton) cocok", math.isclose(s, permintaan["permintaan_ton"].sum(), rel_tol=1e-9),
            f"dwh={s:.4f}, sumber={permintaan['permintaan_ton'].sum():.4f}")
        s = _one(cur, "SELECT harga_rata2 FROM dw.fact_tren_kuartalan f JOIN dw.dim_kuartal k USING (kuartal_key) "
                      "WHERE k.kuartal_label='2025Q3'")
        exp = float(tren.loc[tren["kuartal"] == "2025Q3", "harga_rata2"].iloc[0])
        add("Harga rata-rata 2025Q3 cocok", math.isclose(s, exp, rel_tol=1e-9), f"dwh={s:.2f}, hitung ulang={exp:.2f}")
        s = _one(cur, "SELECT round(porsi_batangan_pct::numeric,1) FROM dw.fact_tren_kuartalan f "
                      "JOIN dw.dim_kuartal k USING (kuartal_key) WHERE k.kuartal_label='2025Q3'")
        exp = round(float(tren.loc[tren["kuartal"] == "2025Q3", "porsi_batangan_pct"].iloc[0]), 1)
        add("Porsi batangan 2025Q3 cocok", float(s) == exp, f"dwh={s}, hitung ulang={exp}")

        # 3. Integritas dan kualitas data
        n = _one(cur, "SELECT count(*) FROM dw.fact_harga_harian f LEFT JOIN dw.dim_tanggal d USING (tanggal_key) "
                      "WHERE d.tanggal_key IS NULL")
        add("Tidak ada fakta harga tanpa dimensi tanggal", n == 0, f"orphan={n}")
        n = _one(cur, "SELECT count(*) FROM (SELECT tanggal_key FROM dw.fact_harga_harian "
                      "GROUP BY tanggal_key HAVING count(*) > 1) x")
        add("Satu hari satu baris (grain harian)", n == 0, f"duplikat={n}")
        n = _one(cur, "SELECT count(*) FROM dw.fact_tren_kuartalan WHERE harga_rata2 IS NULL OR perhiasan_ton IS NULL "
                      "OR batangan_koin_ton IS NULL OR porsi_batangan_pct IS NULL")
        add("Fakta tren tanpa nilai kosong (di luar QoQ/YoY)", n == 0, f"null={n}")
        n = _one(cur, "SELECT count(*) FROM dw.fact_harga_harian WHERE harga_terendah > harga_tertinggi")
        add("Harga terendah <= tertinggi", n == 0, f"melanggar={n}")
    return checks
