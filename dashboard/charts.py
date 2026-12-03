"""Pembuat grafik Plotly. Semua angka berasal dari DataFrame hasil query DWH."""
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from style import (GOLD, TEAL, LAV, MUTED, LINE, TEXT, PANEL, BAND, BAND_TEXT, theme, rp, pct, id_num)


def hero_chart(t):
    fig = go.Figure()
    for nama, g in t.groupby("nama_periode", sort=False):
        x0, x1 = g["tanggal_awal"].min(), g["tanggal_awal"].max() + pd.DateOffset(months=3)
        fig.add_shape(type="rect", x0=x0, x1=x1, y0=0, y1=1, yref="paper", fillcolor=BAND.get(nama, "rgba(0,0,0,0)"),
                      line_width=0, layer="below")
        fig.add_annotation(x=x0 + (x1 - x0) / 2, y=1, yref="paper", text=nama, showarrow=False, yanchor="top",
                           font=dict(size=11, color=BAND_TEXT.get(nama, MUTED)))
    yv = t["harga_rata2"] / 1e6
    # pendar emas di bawah garis utama
    fig.add_trace(go.Scatter(x=t["tanggal_awal"], y=yv, mode="lines", line=dict(color="rgba(240,199,102,0.16)", width=11),
                             hoverinfo="skip", showlegend=False))
    yoy = t["harga_naik_yoy_pct"].apply(lambda v: "belum ada pembanding" if pd.isna(v) else pct(v))
    fig.add_trace(go.Scatter(
        x=t["tanggal_awal"], y=yv, mode="lines+markers", name="Harga rata-rata",
        line=dict(color=GOLD, width=2.8), marker=dict(size=6, color="#F0C766"),
        fill="tozeroy", fillgradient=dict(type="vertical", colorscale=[[0, "rgba(217,164,65,0.0)"], [1, "rgba(240,199,102,0.50)"]]),
        customdata=np.column_stack([t["kuartal_label"], t["harga_rata2"].apply(rp), yoy]),
        hovertemplate="<b>%{customdata[0]}</b><br>Harga rata-rata %{customdata[1]}<br>Naik setahun: %{customdata[2]}<extra></extra>"))
    last = t.iloc[-1]
    fig.add_trace(go.Scatter(x=[last["tanggal_awal"]], y=[last["harga_rata2"] / 1e6], mode="markers", hoverinfo="skip",
                             marker=dict(size=15, color="rgba(240,199,102,0.25)", line=dict(color="#F0C766", width=2)),
                             showlegend=False))
    fig.update_yaxes(tickprefix="Rp", ticksuffix=" jt", tickformat=".1f", rangemode="tozero")
    fig.update_xaxes(tickformat="%Y", rangeselector=dict(
        buttons=[dict(count=5, label="5 tahun", step="year", stepmode="backward"),
                 dict(count=10, label="10 tahun", step="year", stepmode="backward"),
                 dict(step="all", label="Semua")],
        bgcolor="rgba(21,29,45,0.9)", activecolor="rgba(217,164,65,0.40)", bordercolor=LINE, borderwidth=1,
        font=dict(color=TEXT, size=12), x=0, y=1.13))
    fig = theme(fig, height=430, legend=False)
    fig.update_layout(margin=dict(l=4, r=8, t=52, b=4))
    return fig


def mini_area(h):
    """Grafik mini harga harian (tanpa sumbu) untuk bagian hero."""
    y = h["harga_akhir"] / 1e6
    fig = go.Figure(go.Scatter(
        x=h["tanggal"], y=y, mode="lines", line=dict(color="#F0C766", width=2.4), fill="tozeroy",
        fillgradient=dict(type="vertical", colorscale=[[0, "rgba(217,164,65,0.0)"], [1, "rgba(240,199,102,0.45)"]]),
        customdata=np.column_stack([h["harga_akhir"].apply(rp)]),
        hovertemplate="<b>%{x|%d %b %Y}</b><br>%{customdata[0]}<extra></extra>"))
    fig = theme(fig, height=190, legend=False)
    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False, range=[float(y.min()) * 0.985, float(y.max()) * 1.01], gridcolor="rgba(0,0,0,0)")
    fig.update_layout(margin=dict(l=0, r=0, t=4, b=0))
    return fig


def donut(last):
    p, b = float(last["perhiasan_ton"]), float(last["batangan_koin_ton"])
    share = b / (p + b) * 100
    fig = go.Figure(go.Pie(
        values=[b, p], labels=["Batangan dan koin", "Perhiasan"], hole=0.74, sort=False, direction="clockwise",
        marker=dict(colors=[TEAL, LAV], line=dict(color="#0E1420", width=3)), textinfo="none",
        hovertemplate="<b>%{label}</b><br>%{value:.1f} ton (%{percent})<extra></extra>"))
    fig.add_annotation(text=f"<b>{id_num(share, 1)}%</b>", x=0.5, y=0.54, showarrow=False,
                       font=dict(size=36, color=TEAL, family="Sora, sans-serif"))
    fig.add_annotation(text="dari permintaan<br>adalah batangan", x=0.5, y=0.35, showarrow=False, font=dict(size=12, color=MUTED))
    return theme(fig, height=320)


def scatter_chart(t):
    fig = go.Figure()
    for nama, g in t.groupby("nama_periode", sort=False):
        fig.add_trace(go.Scatter(
            x=g["harga_rata2"] / 1e6, y=g["porsi_batangan_pct"], mode="markers", name=nama,
            marker=dict(size=9, color=BAND_TEXT.get(nama, MUTED), opacity=0.85, line=dict(color="#0E1420", width=1)),
            customdata=np.column_stack([g["kuartal_label"], g["harga_rata2"].apply(rp)]),
            hovertemplate="<b>%{customdata[0]}</b><br>Harga %{customdata[1]}<br>Porsi batangan %{y:.1f}%<extra></extra>"))
    if len(t) >= 5:
        k, b = np.polyfit(t["harga_rata2"] / 1e6, t["porsi_batangan_pct"], 1)
        xs = np.array([t["harga_rata2"].min(), t["harga_rata2"].max()]) / 1e6
        fig.add_trace(go.Scatter(x=xs, y=k * xs + b, mode="lines", name="Kecenderungan", hoverinfo="skip",
                                 line=dict(color=MUTED, width=1.5, dash="dot")))
    fig.update_xaxes(tickprefix="Rp", ticksuffix=" jt", tickformat=".1f", title=dict(text="Harga rata-rata per gram", font=dict(color=MUTED, size=12)))
    fig.update_yaxes(ticksuffix="%", title=dict(text="Porsi batangan", font=dict(color=MUTED, size=12)), range=[0, 100])
    fig = theme(fig, height=390)
    fig.update_layout(legend=dict(orientation="h", y=-0.32, x=0, font=dict(size=12, color=MUTED), bgcolor="rgba(0,0,0,0)"))
    return fig


def composition_chart(t):
    g = t.groupby("tahun").agg(p=("perhiasan_ton", "sum"), b=("batangan_koin_ton", "sum"), n=("kuartal_label", "count")).reset_index()
    tot = g["p"] + g["b"]
    g["bp"] = g["b"] / tot * 100
    g["pp"] = 100 - g["bp"]
    note = g["n"].apply(lambda n: "" if n == 4 else f"<br><i>baru {n} kuartal</i>")
    fig = go.Figure()
    fig.add_trace(go.Bar(x=g["tahun"], y=g["pp"], name="Perhiasan", marker_color=LAV, customdata=np.column_stack([g["p"], note]),
                         hovertemplate="<b>%{x}</b><br>Perhiasan %{y:.1f}% (%{customdata[0]:.1f} ton)%{customdata[1]}<extra></extra>"))
    fig.add_trace(go.Bar(x=g["tahun"], y=g["bp"], name="Batangan dan koin", marker_color=TEAL,
                         text=g["bp"].apply(lambda v: f"{v:.0f}%"), textposition="inside", textangle=0, insidetextanchor="middle", textfont=dict(color="#06221F", size=11),
                         customdata=np.column_stack([g["b"], note]),
                         hovertemplate="<b>%{x}</b><br>Batangan %{y:.1f}% (%{customdata[0]:.1f} ton)%{customdata[1]}<extra></extra>"))
    fig.update_layout(barmode="stack", bargap=0.25)
    fig.update_yaxes(ticksuffix="%", range=[0, 100])
    fig.update_xaxes(dtick=1 if len(g) <= 8 else 2, tickformat="d")
    return theme(fig, height=340)


def periode_bars(t):
    g = t.groupby(["periode_pasar_key", "nama_periode"]).agg(h=("harga_rata2", "mean")).reset_index().sort_values("periode_pasar_key", ascending=False)
    fig = go.Figure(go.Bar(
        x=g["h"] / 1e6, y=g["nama_periode"], orientation="h", marker_color=GOLD,
        text=g["h"].apply(rp), textposition="outside", cliponaxis=False, textfont=dict(color="#EEF1F7", size=12),
        hovertemplate="<b>%{y}</b><br>Rata-rata harga %{text}<extra></extra>"))
    fig = theme(fig, height=260, legend=False)
    fig.update_xaxes(visible=False, range=[0, (g["h"].max() / 1e6) * 1.3])
    fig.update_yaxes(showgrid=False)
    return fig


def daily_chart(h):
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=h["tanggal"], y=h["harga_tertinggi"] / 1e6, mode="lines", line=dict(width=0), hoverinfo="skip", showlegend=False))
    fig.add_trace(go.Scatter(x=h["tanggal"], y=h["harga_terendah"] / 1e6, mode="lines", line=dict(width=0), fill="tonexty",
                             fillcolor="rgba(217,164,65,0.22)", name="Rentang dalam sehari", hoverinfo="skip"))
    fig.add_trace(go.Scatter(
        x=h["tanggal"], y=h["harga_akhir"] / 1e6, mode="lines+markers", name="Harga akhir hari", line=dict(color=GOLD, width=2.2),
        marker=dict(size=5, color=GOLD),
        customdata=np.column_stack([h["harga_awal"].apply(rp), h["harga_akhir"].apply(rp), h["harga_tertinggi"].apply(rp),
                                    h["harga_terendah"].apply(rp), h["jumlah_update"]]),
        hovertemplate="<b>%{x|%d %b %Y}</b><br>Awal %{customdata[0]} · akhir %{customdata[1]}<br>Tertinggi %{customdata[2]} · terendah %{customdata[3]}<br>Diperbarui %{customdata[4]}x<extra></extra>"))
    fig = theme(fig, height=380)
    fig.update_yaxes(tickprefix="Rp", ticksuffix=" jt", tickformat=".2f")
    fig.update_xaxes(tickformat="%d %b")
    fig.update_layout(legend=dict(orientation="h", y=-0.2, x=0, font=dict(size=12, color=MUTED), bgcolor="rgba(0,0,0,0)"))
    return fig