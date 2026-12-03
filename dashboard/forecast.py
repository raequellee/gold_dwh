"""Proyeksi tren harga emas: random walk dengan drift pada log rata-rata harga bulanan, dengan pita dari variasi bulanan.

Bukan regresi: drift = rata-rata pertumbuhan bulanan pada jendela terpilih."""
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from style import GOLD, theme


def monthly_series(harian):
    """Rata-rata harga akhir per bulan. Bulan terakhir dibuang bila datanya belum penuh."""
    s = harian.set_index("tanggal")["harga_akhir"].astype(float).resample("MS").mean().dropna()
    last_day = harian["tanggal"].max()
    if last_day != last_day + pd.offsets.MonthEnd(0):
        s = s.iloc[:-1]
    return s


def fit_forecast(s, window, horizon):
    """Teruskan tren dari titik data terakhir: rata-rata pertumbuhan bulanan (drift) pada `window` bulan terakhir."""
    hist = s.iloc[-window:]
    y = np.log(hist.values)
    r = np.diff(y)                       # perubahan log harga tiap bulan
    drift, vol = r.mean(), r.std(ddof=1)
    h = np.arange(1, horizon + 1, dtype=float)
    mid = y[-1] + drift * h              # mulai dari titik data terakhir
    se = vol * np.sqrt(h)                # makin jauh makin lebar
    idx = pd.date_range(s.index[-1] + pd.offsets.MonthBegin(1), periods=horizon, freq="MS")
    pred = pd.DataFrame({"tanggal": idx, "mid": np.exp(mid), "lo": np.exp(mid - 1.96 * se), "hi": np.exp(mid + 1.96 * se)})
    laju = (np.exp(drift) - 1) * 100
    return pred, laju, hist


def backtest(s, window, steps=6):
    """Uji mundur: latih sampai `steps` bulan sebelum data terakhir, bandingkan dengan harga sebenarnya."""
    train, test = s.iloc[:-steps], s.iloc[-steps:]
    if len(train) < window:
        return None
    pred, _, _ = fit_forecast(train, window, steps)
    return float(np.mean(np.abs(pred["mid"].values - test.values) / test.values) * 100)


def backtest_rolling(s, window, steps=6, n_origin=60):
    """Uji mundur bergulir: ulangi proyeksi `steps` bulan dari banyak titik asal (60 bulan terakhir).
    Membandingkan galat model dengan patokan sederhana 'harga tetap', dan mengukur seberapa sering harga
    sebenarnya masuk pita perkiraan."""
    m_model, m_naif, cover = [], [], []
    for i in range(len(s) - steps - n_origin + 1, len(s) - steps + 1):
        train, test = s.iloc[:i], s.iloc[i:i + steps].values
        if i < window + 1 or len(test) < steps:
            continue
        pred, _, _ = fit_forecast(train, window, steps)
        m_model.append(np.mean(np.abs(pred["mid"].values - test) / test) * 100)
        m_naif.append(np.mean(np.abs(train.iloc[-1] - test) / test) * 100)
        cover.append(np.mean((test >= pred["lo"].values) & (test <= pred["hi"].values)) * 100)
    if not m_model:
        return None
    m_model, m_naif = np.array(m_model), np.array(m_naif)
    return {"n": len(m_model), "mape_model": float(m_model.mean()), "mape_naif": float(m_naif.mean()),
            "menang": float((m_model < m_naif).mean() * 100), "cakupan": float(np.mean(cover))}


def chart(hist, pred):
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=pred["tanggal"], y=pred["hi"] / 1e6, mode="lines", line=dict(width=0), hoverinfo="skip", showlegend=False))
    fig.add_trace(go.Scatter(x=pred["tanggal"], y=pred["lo"] / 1e6, mode="lines", line=dict(width=0), fill="tonexty",
                             fillcolor="rgba(217,164,65,0.18)", name="Rentang perkiraan", hoverinfo="skip"))
    fig.add_trace(go.Scatter(x=hist.index, y=hist.values / 1e6, mode="lines+markers", name="Rata-rata bulanan (data)",
                             line=dict(color=GOLD, width=2.4), marker=dict(size=4, color=GOLD),
                             hovertemplate="<b>%{x|%b %Y}</b><br>Rp%{y:.2f} jt<extra></extra>"))
    xs = [hist.index[-1]] + list(pred["tanggal"])
    ys = [hist.values[-1] / 1e6] + list(pred["mid"] / 1e6)
    fig.add_trace(go.Scatter(x=xs, y=ys, mode="lines", name="Proyeksi tren", line=dict(color="#F0C766", width=2.4, dash="dash"),
                             hovertemplate="<b>%{x|%b %Y}</b><br>Proyeksi Rp%{y:.2f} jt<extra></extra>"))
    fig.update_yaxes(tickprefix="Rp", ticksuffix=" jt", tickformat=".1f")
    fig.update_xaxes(tickformat="%b %Y")
    return theme(fig, height=380)