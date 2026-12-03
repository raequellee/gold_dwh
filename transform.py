"""TRANSFORM: aturan TC/TS/TE/TB/TV sesuai desain ETL di dokumen UTS (BI-DW-001)."""
import pandas as pd
from config import EXPECTED_QUARTERS, WGC_SHEETS


class ValidationError(Exception):
    pass


# TB-001: periode pasar (batas kuartal, format YYYYQn)
PERIODE_PASAR = [
    ("Sebelum pandemi", "2010Q1", "2019Q4", "Harga relatif stabil dan naik bertahap"),
    ("Pandemi", "2020Q1", "2021Q4", "Ketidakpastian ekonomi akibat pandemi"),
    ("Landai", "2022Q1", "2024Q1", "Harga bergerak mendatar"),
    ("Lonjakan", "2024Q2", "2025Q3", "Harga naik tajam"),
]

# TB-002: status kualitas data
KUALITAS = [
    ("Normal", "Tidak ada catatan kualitas khusus"),
    ("Harga berubah dalam sehari", "Harga Antam berubah lebih dari sekali pada hari tersebut"),
    ("Tanpa pembanding tahun lalu", "Kuartal awal (2010) belum punya pembanding YoY"),
]


def periode_untuk(kuartal):
    for nama, awal, akhir, _ in PERIODE_PASAR:
        if awal <= kuartal <= akhir:
            return nama
    return None


def transform_harga(antam_raw):
    """TC-001, TC-002, TS-001: buang kolom duplikat, satu hari satu baris."""
    df = antam_raw.drop(columns=["Time (ms)"]).copy()                      # TC-001
    df["Date"] = pd.to_datetime(df["Date"], errors="coerce")               # TS-001
    if df["Date"].isna().any() or df["Gold Price"].isna().any():
        raise ValidationError("Ada tanggal/harga Antam yang kosong atau tidak valid")
    df = df.sort_values("Date", kind="stable")
    df["tanggal"] = df["Date"].dt.normalize()
    harian = (df.groupby("tanggal")["Gold Price"]
                .agg(harga_awal="first", harga_akhir="last", harga_tertinggi="max",
                     harga_terendah="min", jumlah_update="count")
                .reset_index())                                             # TC-002
    harian["kuartal"] = harian["tanggal"].dt.to_period("Q").astype(str)
    harian["kualitas"] = harian.apply(                                      # TB-002
        lambda r: KUALITAS[1][0] if r["harga_tertinggi"] != r["harga_terendah"] else KUALITAS[0][0], axis=1)
    harian["tanggal"] = harian["tanggal"].dt.date
    return harian


def transform_permintaan(wgc_raw):
    """TC-003, TS-002, TS-004: label kuartal Q1'10 -> 2010Q1, satuan ton, bentuk panjang (TS-003)."""
    df = wgc_raw.copy()
    df["kuartal"] = df["label"].apply(lambda x: f"20{x[-2:]}{x[:2]}")       # TS-002
    df["jenis_produk"] = df["sheet"].map(WGC_SHEETS)
    df["permintaan_ton"] = pd.to_numeric(df["nilai_ton"], errors="coerce")
    if df["permintaan_ton"].isna().any():
        raise ValidationError("Ada nilai permintaan WGC yang kosong/tidak numerik")
    return df[["kuartal", "jenis_produk", "permintaan_ton"]].sort_values(["kuartal", "jenis_produk"]).reset_index(drop=True)


def transform_tren(harian, permintaan):
    """TE-001..TE-004, TB-001, TB-002: ringkas kuartalan, gabung (inner join), hitung porsi & persen kenaikan."""
    kuartalan = (harian.groupby("kuartal")
                 .agg(harga_rata2=("harga_akhir", "mean"), harga_tertinggi=("harga_tertinggi", "max"),
                      harga_terendah=("harga_terendah", "min"), jumlah_hari=("tanggal", "count"))
                 .reset_index())                                            # TE-001
    wide = permintaan.pivot(index="kuartal", columns="jenis_produk", values="permintaan_ton").reset_index()
    wide = wide.rename(columns={"Perhiasan": "perhiasan_ton", "Batangan/koin": "batangan_koin_ton"})
    tren = kuartalan.merge(wide, on="kuartal", how="inner").sort_values("kuartal").reset_index(drop=True)  # TE-002
    tren["porsi_batangan_pct"] = tren["batangan_koin_ton"] / (tren["perhiasan_ton"] + tren["batangan_koin_ton"]) * 100  # TE-003
    tren["harga_naik_qoq_pct"] = tren["harga_rata2"].pct_change(1) * 100    # TE-004
    tren["harga_naik_yoy_pct"] = tren["harga_rata2"].pct_change(4) * 100
    tren["periode_pasar"] = tren["kuartal"].apply(periode_untuk)           # TB-001
    tren["kualitas"] = tren["kuartal"].apply(                               # TB-002
        lambda k: KUALITAS[2][0] if k.startswith("2010") else KUALITAS[0][0])
    return tren


def validate_clean(antam_raw, harian, permintaan, tren):
    """TV-001..TV-003: pemeriksaan jumlah dan data kosong. Raise ValidationError bila gagal."""
    errs = []
    n_unik = pd.to_datetime(antam_raw["Date"]).dt.normalize().nunique()
    if len(harian) != n_unik:                                               # TV-001
        errs.append(f"TV-001: harian {len(harian)} baris, tanggal unik {n_unik}")
    if permintaan["kuartal"].nunique() != EXPECTED_QUARTERS or len(permintaan) != 2 * EXPECTED_QUARTERS:  # TV-002
        errs.append(f"TV-002: permintaan {len(permintaan)} baris, kuartal {permintaan['kuartal'].nunique()}")
    if len(tren) != EXPECTED_QUARTERS:
        errs.append(f"TV-002: tren {len(tren)} baris, seharusnya {EXPECTED_QUARTERS}")
    kosong = tren.drop(columns=["harga_naik_qoq_pct", "harga_naik_yoy_pct"]).isna().sum().sum()   # TV-003
    if kosong:
        errs.append(f"TV-003: tren punya {kosong} nilai kosong di luar kolom persen kenaikan")
    if tren["harga_naik_qoq_pct"].isna().sum() != 1 or tren["harga_naik_yoy_pct"].isna().sum() != 4:
        errs.append("TV-003: jumlah NaN pada QoQ/YoY tidak sesuai (seharusnya 1 dan 4)")
    if tren["periode_pasar"].isna().any():
        errs.append("TB-001: ada kuartal tanpa periode pasar")
    if errs:
        raise ValidationError("; ".join(errs))
