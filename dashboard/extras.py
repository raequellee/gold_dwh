"""Fitur interaktif tambahan: simulasi emas, pola musiman, usulan stok. Semua dihitung dari data DWH."""
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from style import GOLD, TEAL, LAV, MUTED, TEXT, LINE, UP, DOWN, BULAN, theme, rp, pct, id_num


# ---------- Simulasi emas ----------
def simulate(h, start, nominal, monthly):
    """Simulasi beli emas pada harga Antam historis (harga akhir hari). Tanpa selisih jual-beli, biaya, dan pajak."""
    d = h[h["tanggal"] >= pd.Timestamp(start)].reset_index(drop=True)
    if d.empty:
        return None
    price = d["harga_akhir"].astype(float).to_numpy()
    buys = np.zeros(len(d))
    if monthly:
        first_idx = d.groupby(d["tanggal"].dt.to_period("M")).head(1).index
        buys[first_idx] = nominal
    else:
        buys[0] = nominal
    gram = np.cumsum(buys / price)
    modal = np.cumsum(buys)
    return pd.DataFrame({"tanggal": d["tanggal"], "harga": price, "gram": gram, "modal": modal, "nilai": gram * price})


def sim_chart(s):
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=s["tanggal"], y=s["modal"] / 1e6, mode="lines", name="Modal yang dikeluarkan",
                             line=dict(color=MUTED, width=2, dash="dot", shape="hv"),
                             customdata=s["modal"].apply(rp), hovertemplate="Modal %{customdata}<extra></extra>"))
    fig.add_trace(go.Scatter(x=s["tanggal"], y=s["nilai"] / 1e6, mode="lines", name="Nilai emas",
                             line=dict(color="#F0C766", width=2.8), fill="tonexty", fillcolor="rgba(217,164,65,0.16)",
                             customdata=np.column_stack([s["nilai"].apply(rp), s["gram"].round(2)]),
                             hovertemplate="<b>%{x|%d %b %Y}</b><br>Nilai emas %{customdata[0]}<br>Kepemilikan %{customdata[1]} gram<extra></extra>"))
    fig.update_yaxes(tickprefix="Rp", ticksuffix=" jt", tickformat=",.0f")
    return theme(fig, height=380)


# ---------- Pola musiman ----------
def monthly_changes(harian):
    m = harian.assign(ym=harian["tanggal"].dt.to_period("M")).groupby("ym")["harga_akhir"].last()
    chg = m.pct_change() * 100
    return pd.DataFrame({"tahun": chg.index.year, "bulan": chg.index.month, "chg": chg.to_numpy()})


def heatmap(mc):
    piv = mc.pivot(index="tahun", columns="bulan", values="chg").reindex(columns=range(1, 13))
    lim = float(np.nanpercentile(np.abs(piv.to_numpy()), 95)) or 5
    fig = go.Figure(go.Heatmap(
        z=piv.to_numpy(), x=BULAN, y=[str(i) for i in piv.index], zmid=0, zmin=-lim, zmax=lim, xgap=3, ygap=3,
        colorscale=[[0, "#E07070"], [0.5, "#1B2436"], [1, "#3CC0B0"]], texttemplate="%{z:.1f}", textfont=dict(size=10, color=TEXT),
        colorbar=dict(title=dict(text="% per bulan", font=dict(color=MUTED, size=11)), tickfont=dict(color=MUTED, size=10), thickness=10, len=0.8),
        hovertemplate="<b>%{x} %{y}</b><br>Perubahan %{z:.1f}% dari bulan sebelumnya<extra></extra>"))
    fig.update_yaxes(autorange="reversed", type="category", gridcolor="rgba(0,0,0,0)")
    fig.update_xaxes(side="top", gridcolor="rgba(0,0,0,0)")
    return theme(fig, height=max(320, 26 * len(piv) + 90), legend=False)


def season_table(mc):
    g = mc.dropna().groupby("bulan")["chg"].agg(rata="mean", naik=lambda s: (s > 0).mean() * 100, n="count").reindex(range(1, 13))
    return g


def season_bar(g):
    colors = [TEAL if v >= 0 else DOWN for v in g["rata"]]
    fig = go.Figure(go.Bar(
        x=BULAN, y=g["rata"], marker_color=colors,
        text=["0,0%" if abs(v) < 0.05 else ("+" if v >= 0 else "") + id_num(v, 1) + "%" for v in g["rata"]], textposition="outside", cliponaxis=False,
        textfont=dict(color=TEXT, size=11),
        customdata=np.column_stack([g["naik"].round(0), g["n"]]),
        hovertemplate="<b>%{x}</b><br>Rata-rata %{y:.2f}% per bulan<br>Naik pada %{customdata[0]:.0f}% dari %{customdata[1]} tahun<extra></extra>"))
    fig.update_yaxes(ticksuffix="%", zeroline=True, zerolinecolor=LINE)
    return theme(fig, height=300, legend=False)


# ---------- Usulan stok ----------
def alloc_bar(p_lalu, p_usul):
    fig = go.Figure()
    fig.add_trace(go.Bar(y=["Setahun lalu", "Usulan sekarang"], x=[100 - p_lalu, 100 - p_usul], orientation="h", name="Perhiasan",
                         marker_color=LAV, text=[f"{100 - p_lalu:.0f}%", f"{100 - p_usul:.0f}%"], textposition="inside",
                         textfont=dict(color="#16182B", size=13), hovertemplate="Perhiasan %{x:.1f}%<extra></extra>"))
    fig.add_trace(go.Bar(y=["Setahun lalu", "Usulan sekarang"], x=[p_lalu, p_usul], orientation="h", name="Batangan dan koin",
                         marker_color=TEAL, text=[f"{p_lalu:.0f}%", f"{p_usul:.0f}%"], textposition="inside",
                         textfont=dict(color="#06221F", size=13), hovertemplate="Batangan %{x:.1f}%<extra></extra>"))
    fig.update_layout(barmode="stack", bargap=0.35)
    fig.update_xaxes(range=[0, 100], tickvals=[0, 20, 40, 60, 80, 100], ticksuffix="%")
    fig.update_yaxes(gridcolor="rgba(0,0,0,0)")
    fig = theme(fig, height=230)
    fig.update_layout(margin=dict(l=4, r=26, t=36, b=4),
                      legend=dict(orientation="h", x=0, y=1.2, yanchor="bottom", traceorder="normal",
                                  font=dict(size=12, color=MUTED), bgcolor="rgba(0,0,0,0)"))
    return fig