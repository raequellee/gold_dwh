"""Insight otomatis dari data terfilter: apa yang terjadi, dugaan penyebab, dampak, rekomendasi."""
import numpy as np
from style import GOLD, TEAL, LAV, id_num, pct, rp


def _porsi(df):
    tot = df["perhiasan_ton"].sum() + df["batangan_koin_ton"].sum()
    return df["batangan_koin_ton"].sum() / tot * 100 if tot else float("nan")


def build(t):
    first, last = t.iloc[0], t.iloc[-1]
    out = []
    # 1. Harga
    naik = (last["harga_rata2"] / first["harga_rata2"] - 1) * 100
    arah = "naik" if naik >= 0 else "turun"
    out.append(dict(c=GOLD, judul="Harga emas", apa=f"Harga rata-rata {arah} {pct(abs(naik), 0)}, dari {rp(first['harga_rata2'])} ({first['kuartal_label']}) ke {rp(last['harga_rata2'])} ({last['kuartal_label']}).",
                    mengapa="Dugaan: ketidakpastian ekonomi mendorong emas dipakai sebagai lindung nilai.",
                    dampak="Modal yang tertahan di stok ikut membesar, dan risiko selisih harga antar kuartal makin tinggi.",
                    saran="Tetapkan batas modal stok per kuartal dan tinjau pembelian bila kenaikan tahunan melewati 30% (usulan ambang)."))
    # 2. Porsi batangan
    if len(t) >= 8:
        a, b, ket = _porsi(t.head(4)), _porsi(t.tail(4)), f"{t.iloc[0]['kuartal_label']}-{t.iloc[3]['kuartal_label']} ke {t.iloc[-4]['kuartal_label']}-{last['kuartal_label']}"
        ta, tb = t.head(4)["perhiasan_ton"].sum(), t.tail(4)["perhiasan_ton"].sum()
        catatan = " Angka ini gabungan 4 kuartal pertama dan 4 kuartal terakhir, jadi bisa berbeda dari KPI di atas."
    else:
        a, b, ket = first["porsi_batangan_pct"], last["porsi_batangan_pct"], f"{first['kuartal_label']} ke {last['kuartal_label']}"
        ta, tb = first["perhiasan_ton"], last["perhiasan_ton"]
        catatan = ""
    geser = "bergeser ke batangan" if b > a else "bergeser ke perhiasan"
    out.append(dict(c=TEAL, judul="Minat beli", apa=f"Porsi batangan {geser}: {pct(a)} menjadi {pct(b)} ({ket}). Permintaan perhiasan {id_num(ta, 1)} ton menjadi {id_num(tb, 1)} ton.{catatan}",
                    mengapa="Dugaan: saat harga tinggi, pembeli memilih emas sebagai investasi, sedangkan perhiasan menambah ongkos pembuatan.",
                    dampak="Stok perhiasan berisiko menumpuk, sementara batangan bisa cepat habis.",
                    saran="Geser komposisi stok bertahap ke batangan dan pertahankan perhiasan pilihan yang laku."))
    # 3. Hubungan
    if len(t) >= 8:
        r = float(np.corrcoef(t["harga_rata2"], t["porsi_batangan_pct"])[0, 1])
        kuat = "lemah" if abs(r) < 0.3 else ("sedang" if abs(r) < 0.6 else "kuat")
        arah_r = "searah" if r > 0 else "berlawanan arah"
        out.append(dict(c=LAV, judul="Hubungan harga dan minat", apa=f"Korelasi harga dengan porsi batangan r = {id_num(r, 2)}: hubungan {kuat} dan {arah_r}.",
                        mengapa="Dugaan: harga bukan satu-satunya faktor; musim, tren investasi, dan daya beli ikut berperan.",
                        dampak="Harga saja tidak cukup untuk memperkirakan kebutuhan stok. Ini hubungan, bukan sebab-akibat.",
                        saran="Tambahkan faktor lain (misalnya musim dan daya beli) sebelum membuat model prediksi stok."))
    return out


def card(i):
    return (f'<div class="ins" style="--c:{i["c"]}"><h4>{i["judul"]}</h4>'
            f'<p><b>Apa yang terjadi.</b> {i["apa"]}</p><p><b>Mengapa.</b> {i["mengapa"]}</p>'
            f'<p><b>Dampak.</b> {i["dampak"]}</p><p><b>Rekomendasi.</b> {i["saran"]}</p></div>')