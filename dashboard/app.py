"""Dashboard BI Toko Emas Nusantara. Jalankan dari folder proyek:  streamlit run dashboard/app.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import pandas as pd
import streamlit as st

import charts
import extras
import forecast
import insights
import queries
from style import CSS, INGOT, GOLD, TEAL, LAV, UP, DOWN, id_num, pct, rp, spark, tgl_id

BULAN_PENUH = ["Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli", "Agustus", "September", "Oktober", "November", "Desember"]

st.set_page_config(page_title="Harga emas dan minat beli batangan", page_icon=None, layout="wide")
st.markdown(CSS, unsafe_allow_html=True)
CFG = {"displayModeBar": False}

# ---------- Data dari Data Warehouse ----------
try:
    tren_all = queries.load_tren()
    harian_all = queries.load_harian()
except Exception as exc:  # noqa: BLE001
    st.error("Dashboard belum bisa membaca Data Warehouse.")
    st.write("Pastikan PostgreSQL berjalan, ETL sudah dijalankan (`python run_etl.py`), dan isi `.env` benar.")
    st.caption(f"Detail teknis: {exc}")
    st.stop()

# ---------- Header: nama toko di kiri, menu di kanan ----------
admin = st.query_params.get("admin") == "1"   # halaman validasi hanya muncul lewat alamat ?admin=1 (untuk demo ke dosen)
labels = ["Ringkasan", "Simulasi emas", "Pola musiman", "Proyeksi tren", "Stok toko", "Detail harian"] + (["Validasi data"] if admin else [])
cur_nav = st.session_state.get("nav") or "Ringkasan"
idx = labels.index(cur_nav) + 1 if cur_nav in labels else 1
c_brand, c_nav = st.columns([4, 6], vertical_alignment="center")
with c_brand:
    st.markdown(
        f'<style>.st-key-nav button:nth-of-type({idx}) {{ border-bottom: 2px solid #D9A441 !important; }} '
        f'.st-key-nav button:nth-of-type({idx}) * {{ color: #D9A441 !important; }}</style>'
        f'<div class="brand">{INGOT}<b>Toko Emas Nusantara</b></div>', unsafe_allow_html=True)
with c_nav:
    page = st.pills("Menu", labels, selection_mode="single", default="Ringkasan", key="nav", label_visibility="collapsed") or "Ringkasan"
st.markdown('<div class="navline"></div>', unsafe_allow_html=True)


# ---------- Halaman Ringkasan (judul, harga terakhir, filter, dan KPI ada di sini saja) ----------
def tab_ringkasan():
    st.markdown('<h1 class="hl">Tren Harga Emas dan Minat Beli Batangan</h1>', unsafe_allow_html=True)

    last_day, prev_day = harian_all.iloc[-1], harian_all.iloc[-2]
    delta = float(last_day["harga_akhir"] - prev_day["harga_akhir"])
    delta_pct = delta / float(prev_day["harga_akhir"]) * 100
    arah = "up" if delta >= 0 else "down"
    setahun = harian_all[harian_all["tanggal"] > last_day["tanggal"] - pd.Timedelta(days=365)]
    hl, hr = st.columns([5, 7], gap="large")
    with hl:
        st.markdown(f"""
<div class="hero">
  <div class="eyebrow">Harga emas Antam terakhir, {tgl_id(last_day['tanggal'])}</div>
  <div class="price"><span class="rp">Rp</span><span class="gold-text">{id_num(last_day['harga_akhir'])}</span><span class="unit">per gram</span></div>
  <div class="chg {arah}">{'▲' if delta >= 0 else '▼'} Rp{id_num(abs(delta))} ({id_num(abs(delta_pct), 1)}%) dari hari sebelumnya</div>
</div>""", unsafe_allow_html=True)
    with hr:
        lo, hi, cur = float(setahun["harga_terendah"].min()), float(setahun["harga_tertinggi"].max()), float(last_day["harga_akhir"])
        pos = min(max((cur - lo) / (hi - lo) * 100, 0), 100) if hi > lo else 50
        dari_puncak = (cur / hi - 1) * 100
        st.markdown(f"""
<div class="hero" style="padding-top:1.6rem;margin-bottom:1.4rem">
  <div class="eyebrow">Posisi harga terhadap rentang 1 tahun terakhir</div>
    <div style="position:relative;height:8px;border-radius:4px;margin:2.8rem 0 .8rem;background:linear-gradient(90deg,#3CC0B0,#D9A441 55%,#E07070);pointer-events:none">
    <div style="position:absolute;left:{pos:.1f}%;top:-2.4rem;transform:translateX(-50%);font-size:.82rem;font-weight:600;white-space:nowrap">Sekarang: {rp(cur)}</div>
    <div style="position:absolute;left:{pos:.1f}%;top:-1rem;transform:translateX(-50%);width:0;height:0;border-left:6px solid transparent;border-right:6px solid transparent;border-top:8px solid #EEF1F7"></div>
    <div style="position:absolute;left:{pos:.1f}%;top:-4px;transform:translateX(-50%);width:3px;height:16px;background:#EEF1F7"></div>
  </div>
  <div style="display:flex;justify-content:space-between;color:#8F9BB3;font-size:.85rem"><span>Terendah {rp(lo)}</span><span>Tertinggi {rp(hi)}</span></div>
  <div style="margin-top:1.1rem;font-size:.95rem">Harga sekarang <b>{id_num(abs(dari_puncak), 1)}% {'di bawah' if dari_puncak <= 0 else 'di atas'}</b> puncak 1 tahun dan berada di <b>{id_num(pos, 0)}%</b> dari rentangnya.</div>
</div>""", unsafe_allow_html=True)

    periode_list = tren_all.sort_values("periode_pasar_key")["nama_periode"].unique().tolist()
    f1, f2 = st.columns([3, 2], gap="large")
    with f1:
        sel = st.pills("Periode pasar", periode_list, selection_mode="multi", default=periode_list)
    with f2:
        y0, y1 = int(tren_all["tahun"].min()), int(tren_all["tahun"].max())
        yr = st.slider("Rentang tahun", y0, y1, (y0, y1))

    if not sel:
        st.info("Pilih minimal satu periode pasar untuk menampilkan data.")
        return
    t = tren_all[tren_all["nama_periode"].isin(sel) & tren_all["tahun"].between(*yr)].reset_index(drop=True)
    if t.empty:
        st.info("Tidak ada data pada kombinasi filter ini. Perluas rentang tahun atau tambah periode pasar.")
        return

    first, last = t.iloc[0], t.iloc[-1]
    naik = (last["harga_rata2"] / first["harga_rata2"] - 1) * 100
    yoy = last["harga_naik_yoy_pct"]
    tinggi = t.loc[t["harga_tertinggi"].idxmax()]
    beda = last["porsi_batangan_pct"] - first["porsi_batangan_pct"]
    n = 24
    st.markdown(f"""
<div class="kgrid">
  <div class="kc" style="--a:{GOLD}"><div class="l">Harga rata-rata, {last['kuartal_label']}</div><div class="v">{rp(last['harga_rata2'])}</div>
    <div class="d">{'naik' if naik >= 0 else 'turun'} {pct(abs(naik), 0)} sejak {first['kuartal_label']}</div>
    <div class="sp">{spark(t['harga_rata2'].tail(n), GOLD)}</div></div>
  <div class="kc" style="--a:#EEF1F7"><div class="l">Kenaikan setahun, {last['kuartal_label']}</div><div class="v">{'belum ada' if pd.isna(yoy) else pct(yoy)}</div>
    <div class="d">dibanding kuartal yang sama tahun lalu</div>
    <div class="sp">{spark(t['harga_naik_yoy_pct'].tail(n), '#EEF1F7')}</div></div>
  <div class="kc" style="--a:{TEAL}"><div class="l">Porsi batangan, {last['kuartal_label']}</div><div class="v">{pct(last['porsi_batangan_pct'])}</div>
    <div class="d">{'naik' if beda >= 0 else 'turun'} {id_num(abs(beda), 1)} poin sejak {first['kuartal_label']}</div>
    <div class="sp">{spark(t['porsi_batangan_pct'].tail(n), TEAL)}</div></div>
  <div class="kc" style="--a:{LAV}"><div class="l">Harga tertinggi kuartalan</div><div class="v">{rp(tinggi['harga_tertinggi'])}</div>
    <div class="d">pada {tinggi['kuartal_label']}, data sampai {tren_all.iloc[-1]['kuartal_label']}</div>
    <div class="sp">{spark(t['harga_tertinggi'].tail(n), LAV)}</div></div>
</div>""", unsafe_allow_html=True)
    st.caption("Kartu di atas mengikuti filter. Data permintaan WGC tersedia sampai 2025Q3, sedangkan harga emas di bagian atas halaman sampai data harian terakhir.")

    with st.container(border=True):
        st.markdown('<div class="ph">Harga rata-rata per kuartal</div>'
                    '<div class="ps">Latar berwarna menandai periode pasar. Pakai tombol 5 tahun, 10 tahun, atau Semua di atas grafik. Klik satu titik untuk melihat harga hariannya di menu Detail harian.</div>',
                    unsafe_allow_html=True)
        ev = st.plotly_chart(charts.hero_chart(t), width="stretch", config=CFG, key="hero", on_select="rerun", selection_mode="points")
    try:
        pts = ev.selection.points if ev is not None and ev.selection is not None else []
        if pts:
            x = pd.to_datetime(pts[0]["x"])
            q = f"{x.year}Q{(x.month - 1) // 3 + 1}"
            if st.session_state.get("last_click") != q:
                st.session_state["last_click"] = q
                st.session_state["dd_pick"] = q
                st.toast(f"{q} dipilih. Buka menu Detail harian.")
    except Exception:  # noqa: BLE001
        pass

    c1, c2 = st.columns([2, 3], gap="medium")
    with c1:
        with st.container(border=True):
            st.markdown(f'<div class="ph">Siapa yang membeli, {last["kuartal_label"]}</div>'
                        '<div class="ps">Porsi permintaan batangan dan koin dibanding perhiasan.</div>', unsafe_allow_html=True)
            st.plotly_chart(charts.donut(last), width="stretch", config=CFG)
    with c2:
        with st.container(border=True):
            st.markdown('<div class="ph">Komposisi permintaan per tahun</div>'
                        '<div class="ps">Porsi perhiasan dan batangan dari total ton yang diminta.</div>', unsafe_allow_html=True)
            st.plotly_chart(charts.composition_chart(t), width="stretch", config=CFG)

    c3, c4 = st.columns([3, 2], gap="medium")
    with c3:
        with st.container(border=True):
            st.markdown('<div class="ph">Saat harga naik, porsi batangan cenderung ikut naik</div>'
                        '<div class="ps">Tiap titik adalah satu kuartal. Ini hubungan, bukan sebab-akibat.</div>', unsafe_allow_html=True)
            st.plotly_chart(charts.scatter_chart(t), width="stretch", config=CFG)
    with c4:
        with st.container(border=True):
            st.markdown('<div class="ph">Rata-rata harga per periode pasar</div>'
                        '<div class="ps">Dari periode tenang sampai lonjakan.</div>', unsafe_allow_html=True)
            st.plotly_chart(charts.periode_bars(t), width="stretch", config=CFG)

    st.markdown('<div class="ph" style="margin-top:1rem">Insight dan rekomendasi</div>'
                '<div class="ps" style="margin-bottom:.6rem">Dihitung otomatis dari data pada filter yang aktif.</div>', unsafe_allow_html=True)
    cards = insights.build(t)
    # satu grid HTML supaya semua kartu sama tinggi
    st.markdown('<div class="igrid">' + "".join(insights.card(c) for c in cards) + '</div>', unsafe_allow_html=True)


if page == "Ringkasan":
    tab_ringkasan()

# ---------- Simulasi emas ----------
if page == "Simulasi emas":
    st.markdown('<div class="ph">Seandainya kamu membeli emas dari dulu</div>'
                '<div class="ps">Hitung nilai emas hari ini berdasarkan harga Antam historis dari data warehouse.</div>', unsafe_allow_html=True)
    h_first, h_last = harian_all["tanggal"].min(), harian_all["tanggal"].max()
    with st.container(border=True):
        a1, a2, a3 = st.columns([1.2, 1, 1], gap="large")
        mode = a1.radio("Cara membeli", ["Sekali beli", "Menabung tiap bulan"], horizontal=True, key="sim_mode")
        bulanan = mode == "Menabung tiap bulan"
        nominal = a2.number_input("Nominal per bulan (Rp)" if bulanan else "Nominal pembelian (Rp)", min_value=100_000,
                                  value=1_000_000 if bulanan else 10_000_000, step=500_000, key=f"sim_nom_{bulanan}")
        a2.caption(f"= Rp{id_num(nominal)}")
        default_start = max((h_last - pd.DateOffset(years=5)).date(), h_first.date())
        start = a3.date_input("Mulai dari tanggal", value=default_start, min_value=h_first.date(),
                              max_value=(h_last - pd.Timedelta(days=30)).date(), key="sim_start")
        sim = extras.simulate(harian_all, start, nominal, bulanan)
        if sim is None or len(sim) < 2:
            st.info("Pilih tanggal mulai yang lebih awal.")
        else:
            akhir = sim.iloc[-1]
            untung = akhir["nilai"] - akhir["modal"]
            persen = untung / akhir["modal"] * 100
            tahun = (akhir["tanggal"] - sim.iloc[0]["tanggal"]).days / 365.25
            cagr = ((akhir["nilai"] / akhir["modal"]) ** (1 / tahun) - 1) * 100 if (not bulanan and tahun >= 0.25) else None
            warna = TEAL if untung >= 0 else DOWN
            kartu4 = (("Rata-rata per tahun", pct(cagr), "pertumbuhan majemuk") if cagr is not None
                      else ("Total modal", rp(akhir["modal"]), f"selama {id_num(tahun, 1)} tahun"))
            st.markdown(f"""
<div class="sgrid">
  <div class="kc" style="--a:{GOLD}"><div class="l">Emas yang terkumpul</div><div class="v">{id_num(akhir['gram'], 2)} g</div><div class="d">dibeli pada harga historis</div></div>
  <div class="kc" style="--a:#F0C766"><div class="l">Nilai emas hari ini</div><div class="v">{rp(akhir['nilai'])}</div><div class="d">harga {tgl_id(akhir['tanggal'])}: Rp{id_num(akhir['harga'])}/g</div></div>
  <div class="kc" style="--a:{warna}"><div class="l">{'Untung' if untung >= 0 else 'Rugi'}</div><div class="v">{'+' if untung >= 0 else '-'}{rp(abs(untung))}</div><div class="d">{'+' if persen >= 0 else '-'}{pct(abs(persen))} dari modal</div></div>
  <div class="kc" style="--a:#EEF1F7"><div class="l">{kartu4[0]}</div><div class="v">{kartu4[1]}</div><div class="d">{kartu4[2]}</div></div>
</div>""", unsafe_allow_html=True)
            st.plotly_chart(extras.sim_chart(sim), width="stretch", config=CFG)
    st.caption("Simulasi historis memakai satu harga Antam per hari, tanpa selisih harga jual-beli, biaya, dan pajak. Ini bukan prediksi dan bukan saran investasi.")

# ---------- Pola musiman ----------
if page == "Pola musiman":
    mc = extras.monthly_changes(harian_all)
    st.markdown('<div class="ph">Bulan apa harga emas cenderung naik?</div>'
                '<div class="ps">Perubahan harga akhir bulan dibanding bulan sebelumnya, dihitung dari seluruh data harian.</div>', unsafe_allow_html=True)
    with st.container(border=True):
        st.plotly_chart(extras.heatmap(mc), width="stretch", config=CFG)
    g = extras.season_table(mc)
    c5, c6 = st.columns([3, 2], gap="medium")
    with c5:
        with st.container(border=True):
            st.markdown('<div class="ph">Rata-rata per bulan kalender</div>'
                        '<div class="ps">Hijau berarti rata-rata naik, merah berarti rata-rata turun.</div>', unsafe_allow_html=True)
            st.plotly_chart(extras.season_bar(g), width="stretch", config=CFG)
    with c6:
        best, worst = g["rata"].idxmax(), g["rata"].idxmin()
        st.markdown(f"""
<div class="ins" style="--c:{GOLD}"><h4>Membaca pola musiman</h4>
<p><b>Apa yang terjadi.</b> Rata-rata kenaikan tertinggi ada di bulan {BULAN_PENUH[best - 1]} ({'+' if g.loc[best, 'rata'] >= 0 else ''}{id_num(g.loc[best, 'rata'], 1)}%, naik pada {g.loc[best, 'naik']:.0f}% dari {int(g.loc[best, 'n'])} tahun), dan terendah di bulan {BULAN_PENUH[worst - 1]} ({'+' if g.loc[worst, 'rata'] >= 0 else ''}{id_num(g.loc[worst, 'rata'], 1)}%, naik pada {g.loc[worst, 'naik']:.0f}% dari {int(g.loc[worst, 'n'])} tahun).</p>
<p><b>Mengapa.</b> Dugaan: permintaan musiman seperti hari raya dan musim pernikahan, ditambah pergerakan harga emas dunia.</p>
<p><b>Dampak.</b> Rata-rata bisa terdorong beberapa lonjakan ekstrem di tahun tertentu, jadi baca sebagai kecenderungan, bukan kepastian.</p>
<p><b>Rekomendasi.</b> Jadikan sebagai bahan pertimbangan waktu belanja stok, bukan satu-satunya dasar keputusan.</p></div>""", unsafe_allow_html=True)

# ---------- Proyeksi tren ----------
if page == "Proyeksi tren":
    st.markdown('<div class="ph">Proyeksi tren harga emas</div>'
                '<div class="ps">Garis tren dari rata-rata harga bulanan, diteruskan ke depan. Ini perluasan tren, bukan ramalan.</div>', unsafe_allow_html=True)
    ser = forecast.monthly_series(harian_all)
    with st.container(border=True):
        p1, p2 = st.columns(2, gap="large")
        window = p1.select_slider("Data yang dipakai untuk menarik tren", options=[24, 36, 60], value=36,
                                  format_func=lambda v: f"{v} bulan terakhir", key="prj_window")
        horizon = p2.select_slider("Proyeksi ke depan", options=[3, 6, 12], value=6,
                                   format_func=lambda v: f"{v} bulan", key="prj_horizon")
        pred, laju, hist = forecast.fit_forecast(ser, window, horizon)
        akhir_p = pred.iloc[-1]
        bln = lambda ts: f"{BULAN_PENUH[ts.month - 1]} {ts.year}"  # noqa: E731
        st.markdown(f"""
<div class="sgrid">
  <div class="kc" style="--a:{GOLD}"><div class="l">Rata-rata {bln(ser.index[-1])}</div><div class="v">{rp(ser.iloc[-1])}</div><div class="d">bulan terakhir yang datanya lengkap</div></div>
  <div class="kc" style="--a:#F0C766"><div class="l">Proyeksi {bln(akhir_p['tanggal'])}</div><div class="v">{rp(akhir_p['mid'])}</div><div class="d">jika tren berlanjut</div></div>
  <div class="kc" style="--a:{LAV}"><div class="l">Rentang perkiraan, {bln(akhir_p['tanggal'])}</div><div class="v" style="font-size:1.3rem">{rp(akhir_p['lo'])} - {rp(akhir_p['hi'])}</div><div class="d">makin jauh makin lebar</div></div>
  <div class="kc" style="--a:{TEAL}"><div class="l">Laju tren</div><div class="v">{'+' if laju >= 0 else '-'}{pct(abs(laju), 1)}</div><div class="d">per bulan, dari {window} bulan terakhir</div></div>
</div>""", unsafe_allow_html=True)
        st.plotly_chart(forecast.chart(hist, pred), width="stretch", config=CFG)
    bt = forecast.backtest_rolling(ser, window)
    if bt is not None:
        st.caption(f"Uji mundur bergulir ({bt['n']} titik asal, proyeksi 6 bulan): rata-rata meleset {id_num(bt['mape_model'], 1)}%, "
                   f"dibanding {id_num(bt['mape_naif'], 1)}% bila harga dianggap tetap. Harga sebenarnya masuk rentang perkiraan pada {id_num(bt['cakupan'], 0)}% pengamatan, "
                   "jadi rentang ini bukan jaminan 95%.")
    last_p = harian_all.iloc[-1]
    ref_p = harian_all[harian_all["tanggal"] >= last_p["tanggal"] - pd.DateOffset(months=3)].iloc[0]
    chg3p = (last_p["harga_akhir"] / ref_p["harga_akhir"] - 1) * 100
    catatan = (f" Catatan: harga 3 bulan terakhir {'turun' if chg3p < 0 else 'naik'} {pct(abs(chg3p))}, sedangkan proyeksi memakai laju {window} bulan; metode ini tidak bisa menangkap titik balik."
               if chg3p < 0 else "")
    st.markdown(f"""
<div class="ins" style="--c:{GOLD}"><h4>Membaca proyeksi tren</h4>
<p><b>Apa yang terjadi.</b> Jika tren {window} bulan terakhir berlanjut ({'+' if laju >= 0 else '-'}{id_num(abs(laju), 1)}% per bulan), rata-rata harga {bln(akhir_p['tanggal'])} sekitar {rp(akhir_p['mid'])}, dengan rentang {rp(akhir_p['lo'])} sampai {rp(akhir_p['hi'])}.</p>
<p><b>Mengapa.</b> Proyeksi hanya memperpanjang pola harga masa lalu. Sebab seperti kurs, ketegangan global, dan kebijakan tidak ikut dihitung.</p>
<p><b>Dampak.</b> Makin jauh waktunya, makin lebar rentangnya, jadi cocok untuk perencanaan kasar dan tidak untuk menetapkan harga pasti.{catatan}</p>
<p><b>Rekomendasi.</b> Pakai untuk menyusun tahap belanja stok (beli bertahap), dan perbarui proyeksi tiap bulan setelah data baru masuk.</p></div>""", unsafe_allow_html=True)
    st.caption("Metode: random walk dengan drift pada log rata-rata harga bulanan (drift = rata-rata pertumbuhan bulanan), pita dari variasi bulanan. Bukan ramalan dan bukan saran investasi.")

# ---------- Stok toko ----------
if page == "Stok toko":
    st.markdown('<div class="ph">Usulan komposisi stok untuk toko</div>'
                '<div class="ps">Atur modal stok, lihat usulan pembagian batangan dan perhiasan berdasarkan minat beli terbaru.</div>', unsafe_allow_html=True)
    with st.container(border=True):
        b1, b2, b3 = st.columns([1, 1.3, 1], gap="large")
        modal_stok = b1.number_input("Modal stok (Rp)", min_value=1_000_000, value=500_000_000, step=10_000_000, key="stok_modal")
        b1.caption(f"= Rp{id_num(modal_stok)}")
        dasar = b2.radio("Dasar usulan", ["Rata-rata 4 kuartal terakhir", "Kuartal terakhir", "Rata-rata 8 kuartal terakhir"], key="stok_dasar")
        ambang = b3.slider("Ambang waspada kenaikan setahun (%)", 10, 60, 30, key="stok_ambang")
        n_dasar = {"Rata-rata 4 kuartal terakhir": 4, "Kuartal terakhir": 1, "Rata-rata 8 kuartal terakhir": 8}[dasar]
        p_usul = insights._porsi(tren_all.tail(n_dasar))
        p_lalu = insights._porsi(tren_all.tail(8).head(4))
        harga_now = float(harian_all.iloc[-1]["harga_akhir"])
        alok_b, alok_p = modal_stok * p_usul / 100, modal_stok * (100 - p_usul) / 100
        # Status harga dari DATA HARIAN TERBARU (bukan kuartal terakhir WGC yang sudah tertinggal)
        last_h = harian_all.iloc[-1]
        ref_y = harian_all[harian_all["tanggal"] >= last_h["tanggal"] - pd.DateOffset(years=1)].iloc[0]
        ref_3 = harian_all[harian_all["tanggal"] >= last_h["tanggal"] - pd.DateOffset(months=3)].iloc[0]
        yoy_h = (last_h["harga_akhir"] / ref_y["harga_akhir"] - 1) * 100
        chg3 = (last_h["harga_akhir"] / ref_3["harga_akhir"] - 1) * 100
        waspada = yoy_h >= ambang
        tren3 = f"{'+' if chg3 >= 0 else '-'}{pct(abs(chg3))}"
        st.markdown(f"""
<div class="sgrid">
  <div class="kc" style="--a:{TEAL}"><div class="l">Batangan dan koin</div><div class="v">{rp(alok_b)}</div><div class="d">{pct(p_usul)} dari modal, sekitar {id_num(alok_b / harga_now, 1)} gram</div></div>
  <div class="kc" style="--a:{LAV}"><div class="l">Perhiasan</div><div class="v">{rp(alok_p)}</div><div class="d">{pct(100 - p_usul)} dari modal</div></div>
  <div class="kc" style="--a:#EEF1F7"><div class="l">Dibanding setahun lalu</div><div class="v">{'+' if p_usul >= p_lalu else '-'}{id_num(abs(p_usul - p_lalu), 1)} poin</div><div class="d">porsi batangan: {pct(p_lalu)} menjadi {pct(p_usul)}</div></div>
  <div class="kc" style="--a:{DOWN if waspada else TEAL}"><div class="l">Status kenaikan harga</div><div class="v">{'Waspada' if waspada else 'Terkendali'}</div><div class="d">naik {pct(yoy_h)} setahun, 3 bulan terakhir {tren3} ({tgl_id(last_h['tanggal'])}), ambang {ambang}%</div></div>
</div>""", unsafe_allow_html=True)
        st.plotly_chart(extras.alloc_bar(p_lalu, p_usul), width="stretch", config=CFG)
    if waspada and chg3 < 0:
        saran = (f"Harga naik {pct(yoy_h)} dalam setahun, tetapi turun {pct(abs(chg3))} dalam 3 bulan terakhir. "
                 "Beli bertahap dan jangan tambah stok besar sekaligus; pantau apakah penurunan berlanjut.")
    elif waspada:
        saran = f"Harga naik cepat ({pct(yoy_h)} setahun) dan masih naik. Tahan tambahan stok besar sekaligus, beli bertahap, dan pantau harga tiap minggu."
    else:
        saran = f"Kenaikan harga setahun ({pct(yoy_h)}) masih di bawah ambang. Stok boleh ditambah mengikuti rencana penjualan."
    st.markdown(f'<div class="ins" style="--c:{GOLD}"><h4>Rekomendasi untuk manajer stok</h4><p>{saran}</p>'
                f'<p>Usulan ini sederhana: porsi batangan mengikuti pergeseran minat beli nasional (data World Gold Council sampai {tren_all.iloc[-1]["kuartal_label"]}) dan belum memakai data penjualan toko sendiri. '
                f'Status harga dihitung dari data harian terakhir. Ambang waspada {ambang}% adalah usulan awal yang bisa disesuaikan.</p></div>', unsafe_allow_html=True)

# ---------- Detail harian ----------
if page == "Detail harian":
    st.markdown('<div class="ph">Telusuri harga per hari</div><div class="ps">Pilih kuartal, lalu lihat pergerakan harga hariannya.</div>', unsafe_allow_html=True)
    kuartal_opsi = harian_all["kuartal_label"].drop_duplicates().tolist()
    akhir_q = tren_all.iloc[-1]["kuartal_label"]
    pick = st.session_state.get("dd_pick", akhir_q)
    if pick not in kuartal_opsi:
        pick = kuartal_opsi[-1]
    kuartal_sel = st.selectbox("Kuartal", kuartal_opsi, index=kuartal_opsi.index(pick))
    st.session_state["dd_pick"] = kuartal_sel
    h = harian_all[harian_all["kuartal_label"] == kuartal_sel].reset_index(drop=True)
    with st.container(border=True):
        st.markdown(f'<div class="ph">Harga harian, {kuartal_sel}</div>'
                    '<div class="ps">Pita emas menunjukkan rentang harga tertinggi dan terendah dalam sehari.</div>', unsafe_allow_html=True)
        if len(tren_all[tren_all["kuartal_label"] == kuartal_sel]) == 0:
            st.caption("Kuartal ini belum punya data permintaan WGC, sehingga tidak masuk grafik ringkasan.")
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Harga awal kuartal", rp(h.iloc[0]["harga_awal"]))
        m2.metric("Harga akhir kuartal", rp(h.iloc[-1]["harga_akhir"]),
                  delta=pct((h.iloc[-1]["harga_akhir"] / h.iloc[0]["harga_awal"] - 1) * 100))
        m3.metric("Tertinggi", rp(h["harga_tertinggi"].max()))
        m4.metric("Terendah", rp(h["harga_terendah"].min()))
        st.plotly_chart(charts.daily_chart(h), width="stretch", config=CFG)
    berubah = h[h["status_kualitas"] != "Normal"]
    with st.expander(f"Hari dengan harga berubah lebih dari sekali ({len(berubah)} hari)"):
        st.dataframe(berubah[["tanggal", "harga_awal", "harga_akhir", "harga_tertinggi", "harga_terendah", "jumlah_update"]]
                     .assign(tanggal=lambda d: d["tanggal"].dt.strftime("%d %b %Y")), hide_index=True, width="stretch")

# ---------- Validasi data (hanya ?admin=1) ----------
if admin and page == "Validasi data":
    st.markdown('<div class="ph">Dari sumber sampai dashboard</div>'
                '<div class="ps">Angka di dashboard ini dibaca dari schema dw, bukan dari file mentah.</div>', unsafe_allow_html=True)
    st.markdown("**Alur data:** CSV Antam dan XLSX WGC → extract → staging (raw, clean) → transform → data warehouse (galaxy schema) → dashboard ini")
    counts = queries.load_counts()
    stg = queries.load_optional("staging")
    a, b = st.columns(2, gap="large")
    with a:
        st.markdown("**Jumlah baris di data warehouse**")
        st.dataframe(counts, hide_index=True, width="stretch")
    with b:
        if stg is not None:
            fact = counts.set_index("tabel")["baris"]
            rec = stg.assign(fakta=stg["tabel"].map({"harga_clean": "fact_harga_harian", "permintaan_clean": "fact_permintaan_kuartalan", "tren_clean": "fact_tren_kuartalan"}))
            rec["baris_dwh"] = rec["fakta"].map(fact)
            rec["selisih"] = rec["baris"] - rec["baris_dwh"]
            rec["status"] = rec["selisih"].apply(lambda s: "cocok" if s == 0 else "tidak cocok")
            st.markdown("**Rekonsiliasi staging dan data warehouse**")
            st.dataframe(rec[["tabel", "baris", "baris_dwh", "selisih", "status"]].rename(columns={"baris": "baris_staging"}), hide_index=True, width="stretch")
        else:
            st.caption("Role dashboard ini tidak punya akses ke staging (sesuai prinsip least privilege).")
    audit = queries.load_optional("audit")
    if audit is not None and not audit.empty:
        st.markdown("**Riwayat run ETL terakhir (audit trail)**")
        st.dataframe(audit.assign(logged_at=audit["logged_at"].astype(str).str[:19]), hide_index=True, width="stretch")
    with st.expander("Query yang dipakai untuk grafik ringkasan"):
        st.code(queries.SQL_TREN, language="sql")
    with st.expander("Query yang dipakai untuk detail harian"):
        st.code(queries.SQL_HARIAN, language="sql")


audit_last = queries.load_optional("audit")
stamp = ""
if audit_last is not None and not audit_last.empty:
    ok = audit_last[(audit_last["step"] == "load+validate") & (audit_last["status"] == "OK")]
    if not ok.empty:
        stamp = f" Data terakhir dimuat oleh ETL pada {str(ok.iloc[0]['logged_at'])[:16]}."
st.markdown(f'<div class="foot">Sumber: PostgreSQL schema dw (fact_tren_kuartalan, fact_harga_harian). Harga dari Logam Mulia via Kaggle, permintaan dari World Gold Council GDT Q3 2025.{stamp} '
            'Angka permintaan WGC adalah estimasi yang dapat direvisi.</div>', unsafe_allow_html=True)