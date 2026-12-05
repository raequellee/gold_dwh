import pandas as pd

GOLD, TEAL, LAV = "#D9A441", "#3CC0B0", "#9A9BC4"
INK, PANEL, LINE, TEXT, MUTED = "#0E1420", "#151D2D", "#26324A", "#EEF1F7", "#8F9BB3"
UP, DOWN = "#3CC0B0", "#E07070"
BAND = {"Sebelum pandemi": "rgba(154,155,196,0.05)", "Pandemi": "rgba(224,112,112,0.09)",
        "Landai": "rgba(91,141,239,0.07)", "Lonjakan": "rgba(217,164,65,0.10)"}
BAND_TEXT = {"Sebelum pandemi": LAV, "Pandemi": "#E07070", "Landai": "#7FA3EE", "Lonjakan": GOLD}
BULAN = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]


def id_num(x, nd=0):
    s = f"{x:,.{nd}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


def rp(x):
    return f"Rp{id_num(x / 1e6, 2)} jt" if abs(x) >= 1e6 else f"Rp{id_num(x / 1e3, 0)} rb"


def pct(x, nd=1):
    return f"{id_num(x, nd)}%"


def tgl_id(d):
    d = pd.Timestamp(d)
    return f"{d.day} {BULAN[d.month - 1]} {d.year}"


def spark(values, color, w=118, h=36):
    vs = [float(v) for v in values if not pd.isna(v)]
    if len(vs) < 2:
        return ""
    lo, hi = min(vs), max(vs)
    rng = (hi - lo) or 1.0
    pts = " ".join(f"{1 + i * (w - 2) / (len(vs) - 1):.1f},{h - 3 - (v - lo) / rng * (h - 6):.1f}" for i, v in enumerate(vs))
    ex, ey = pts.split(" ")[-1].split(",")
    return (f'<svg viewBox="0 0 {w} {h}" width="{w}" height="{h}" aria-hidden="true">'
            f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="1.9" stroke-linejoin="round" stroke-linecap="round"/>'
            f'<circle cx="{ex}" cy="{ey}" r="3" fill="{color}"/></svg>')


INGOT = ('<svg width="46" height="32" viewBox="0 0 46 32" aria-hidden="true"><defs>'
         '<linearGradient id="ig1" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#FFE9A6"/><stop offset=".55" stop-color="#D9A441"/><stop offset="1" stop-color="#8A5A12"/></linearGradient>'
         '<linearGradient id="ig2" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#FFF4CC"/><stop offset="1" stop-color="#F0C766"/></linearGradient></defs>'
         '<polygon points="9,5 37,5 45,28 1,28" fill="url(#ig1)"/><polygon points="12,5 34,5 37,11 9,11" fill="url(#ig2)"/>'
         '<polygon points="9,11 37,11 40,19 6,19" fill="#000" opacity=".08"/></svg>')

_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Sora:wght@500;600;700;800&family=DM+Sans:wght@400;500;600&display=swap');
.st-key-nav button { border: 0 !important; border-radius: 0 !important; background: transparent !important; box-shadow: none !important; padding: .55rem .15rem !important; margin-right: .5rem !important; min-height: 0 !important; }
.st-key-nav button * { color: #EEF1F7 !important; font-weight: 600 !important; }
.st-key-nav [data-testid="stBaseButton-pillsActive"], .st-key-nav button[kind="pillsActive"] { border-bottom: 2px solid #D9A441 !important; }
.st-key-nav [data-testid="stBaseButton-pillsActive"] *, .st-key-nav button[kind="pillsActive"] * { color: #D9A441 !important; }
.stApp, [data-testid="stAppViewContainer"] {
  background:
    radial-gradient(1100px 560px at 8% -8%, rgba(217,164,65,0.20), transparent 62%),
    radial-gradient(900px 520px at 100% 4%, rgba(60,192,176,0.08), transparent 58%),
    radial-gradient(800px 600px at 50% 120%, rgba(217,164,65,0.07), transparent 60%),
    __INK__ !important;
}
.stApp, .stApp .stMarkdown, .stApp label { font-family: 'DM Sans', system-ui, sans-serif; }
#MainMenu, footer, header[data-testid="stHeader"] { visibility: hidden; height: 0; }
[data-testid="stHeaderActionElements"] { display: none; }
.block-container { max-width: 1280px; padding-top: 1.4rem; padding-bottom: 3rem; }

.stApp::before { content: ""; position: fixed; inset: 0; z-index: 0; pointer-events: none;
  background-image: radial-gradient(rgba(238,241,247,0.085) 1px, transparent 1px); background-size: 26px 26px;
  -webkit-mask-image: radial-gradient(ellipse 90% 70% at 50% 0%, #000 0%, transparent 80%); mask-image: radial-gradient(ellipse 90% 70% at 50% 0%, #000 0%, transparent 80%); }
[data-testid="stAppViewContainer"]::before { content: ""; position: fixed; z-index: 0; pointer-events: none; width: 46vw; height: 46vw; max-width: 640px; max-height: 640px;
  left: -10vw; top: 28vh; border-radius: 50%; background: radial-gradient(circle, rgba(217,164,65,0.17), transparent 68%); filter: blur(28px); animation: drift 18s ease-in-out infinite alternate; }
[data-testid="stAppViewContainer"]::after { content: ""; position: fixed; z-index: 0; pointer-events: none; width: 40vw; height: 40vw; max-width: 560px; max-height: 560px;
  right: -8vw; top: 52vh; border-radius: 50%; background: radial-gradient(circle, rgba(60,192,176,0.11), transparent 68%); filter: blur(28px); animation: drift 23s ease-in-out infinite alternate-reverse; }
@keyframes drift { from { transform: translate(0,0) scale(1); } to { transform: translate(5vw,-7vh) scale(1.18); } }
[data-testid="stMain"], .block-container { position: relative; z-index: 1; }
.sgrid { display: grid; grid-template-columns: repeat(4, minmax(0,1fr)); gap: 14px; margin: .6rem 0 1rem; }
@media (max-width: 800px) { .sgrid { grid-template-columns: repeat(2, minmax(0,1fr)); } }
@keyframes rise { from { opacity: 0; transform: translateY(14px); } to { opacity: 1; transform: none; } }
@keyframes shine { 0% { background-position: 0% 50%; } 100% { background-position: 200% 50%; } }

.brand { display: flex; align-items: center; gap: .7rem; margin-bottom: 0; animation: rise .5s ease both; }
.brand b { font-family: 'Sora', sans-serif; font-size: 1.05rem; letter-spacing: .01em; }
.brand span { color: __MUTED__; font-size: .85rem; padding-left: .7rem; border-left: 1px solid __LINE__; }
h1.hl { font-family: 'Sora', sans-serif; font-weight: 700; font-size: 2.05rem; line-height: 1.18; margin: 0 0 1.1rem; letter-spacing: -.02em; animation: rise .6s .05s ease both; }
.gold-text { background: linear-gradient(100deg, #FFF3C9 0%, #F0C766 30%, #D9A441 55%, #B9801F 80%, #F0C766 100%); background-size: 200% 100%;
  -webkit-background-clip: text; background-clip: text; color: transparent; animation: shine 7s linear infinite; }
.hero { padding: .3rem 0 .2rem; animation: rise .6s .1s ease both; }
.hero .eyebrow { color: __MUTED__; font-size: .9rem; margin-bottom: .1rem; }
.hero .price { font-family: 'Sora', sans-serif; font-weight: 800; font-size: 3.7rem; line-height: 1.05; letter-spacing: -.03em; display: flex; align-items: baseline; gap: .35rem; flex-wrap: wrap; }
.hero .price .rp { font-size: 1.6rem; font-weight: 600; color: #F0C766; }
.hero .price .unit { font-size: 1rem; font-weight: 500; color: __MUTED__; letter-spacing: 0; }
.chg { display: inline-block; margin: .5rem 0 .9rem; padding: .28rem .75rem; border-radius: 999px; font-size: .88rem; font-weight: 600; }
.chg.up { background: rgba(60,192,176,0.13); color: __UP__; } .chg.down { background: rgba(224,112,112,0.13); color: __DOWN__; }
.chips span { display: inline-block; margin: 0 .5rem .4rem 0; padding: .3rem .75rem; border: 1px solid __LINE__; border-radius: 999px; font-size: .82rem; color: __MUTED__; background: rgba(21,29,45,.6); }
.chips b { color: __TEXT__; font-weight: 600; }

.kgrid { display: grid; grid-template-columns: repeat(4, minmax(0,1fr)); gap: 14px; margin: .9rem 0 1.5rem; }
.kc { position: relative; padding: 1.05rem 1.15rem .9rem; border-radius: 16px; background: linear-gradient(160deg, rgba(255,255,255,0.065), rgba(255,255,255,0.012));
  border: 1px solid rgba(217,164,65,0.17); backdrop-filter: blur(6px); transition: transform .25s ease, border-color .25s ease, box-shadow .25s ease; animation: rise .6s ease both; overflow: hidden; }
.kc:nth-child(2) { animation-delay: .06s; } .kc:nth-child(3) { animation-delay: .12s; } .kc:nth-child(4) { animation-delay: .18s; }
.kc:hover { transform: translateY(-4px); border-color: rgba(217,164,65,0.55); box-shadow: 0 10px 34px -10px rgba(217,164,65,0.35); }
.kc::after { content: ""; position: absolute; inset: 0 0 auto 0; height: 2px; background: linear-gradient(90deg, transparent, var(--a), transparent); opacity: .8; }
.kc .l { color: __MUTED__; font-size: .84rem; }
.kc .v { font-family: 'Sora', sans-serif; font-weight: 700; font-size: 1.85rem; letter-spacing: -.02em; margin: .2rem 0 .1rem; color: var(--a); }
.kc .d { color: __MUTED__; font-size: .8rem; max-width: 60%; line-height: 1.35; }
.kc .sp { position: absolute; right: 1rem; bottom: .8rem; opacity: .95; }

[data-testid="stVerticalBlockBorderWrapper"] { border-radius: 16px !important; border: 1px solid rgba(217,164,65,0.14) !important;
  background: linear-gradient(170deg, rgba(21,29,45,.82), rgba(14,20,32,.55)); padding: .4rem .5rem .2rem; }
.ph { font-family: 'Sora', sans-serif; font-weight: 600; font-size: 1.05rem; margin: .45rem 0 .05rem .3rem; }
.ps { color: __MUTED__; font-size: .84rem; margin: 0 0 .1rem .3rem; }

.ins { background: linear-gradient(165deg, rgba(21,29,45,.9), rgba(14,20,32,.6)); border: 1px solid __LINE__; border-top: 3px solid var(--c); border-radius: 14px; padding: 1.05rem 1.15rem; height: 100%; animation: rise .6s ease both; }
.ins h4 { font-family: 'Sora', sans-serif; font-size: 1rem; margin: 0 0 .65rem; font-weight: 600; color: var(--c); }
.ins p { font-size: .9rem; line-height: 1.52; margin: 0 0 .45rem; color: __TEXT__; }
.ins b { color: var(--c); font-weight: 600; }
.igrid { display: grid; grid-template-columns: repeat(3, minmax(0,1fr)); gap: 14px; align-items: stretch; }
.igrid .ins { height: auto; }
@media (max-width: 800px) { .igrid { grid-template-columns: 1fr; } }
.foot { color: __MUTED__; font-size: .8rem; margin-top: 1.4rem; border-top: 2px solid rgba(217,164,65,.35); padding-top: .8rem; }

div[data-testid="stTabs"] [data-baseweb="tab-list"] { gap: .4rem; }
div[data-testid="stTabs"] [data-baseweb="tab-highlight"], div[data-testid="stTabs"] [data-baseweb="tab-border"] { display: none; }
div[data-testid="stTabs"] button[role="tab"] { padding: .45rem 1.1rem; border-radius: 999px; border: 1px solid __LINE__; background: rgba(21,29,45,.6); }
div[data-testid="stTabs"] button[role="tab"][aria-selected="true"] { background: rgba(217,164,65,.16); border-color: rgba(217,164,65,.6); color: #F0C766; }
@media (max-width: 800px) { .kgrid { grid-template-columns: repeat(2, minmax(0,1fr)); } .hero .price { font-size: 2.7rem; } h1.hl { font-size: 1.55rem; } }
.st-key-nav button * { color: #B9C2D6 !important; transition: color .15s ease; }
.st-key-nav button:hover * { color: #FFFFFF !important; }
.navline { height: 2px; margin: .3rem 0 -.6rem; background: rgba(217,164,65,.35); }
.kgrid .kc { display: grid; grid-template-columns: minmax(0, 1fr) auto; column-gap: .6rem; align-items: end; }
.kgrid .kc .l, .kgrid .kc .v { grid-column: 1 / -1; }
.kgrid .kc .d { grid-column: 1; max-width: none; }
.kgrid .kc .sp { position: static; grid-column: 2; }
@media (max-width: 800px) {
  .kgrid .kc .d { grid-column: 1 / -1; }
  .kgrid .kc .sp { grid-column: 1 / -1; justify-self: end; margin-top: .4rem; }
}
[data-testid="stMetric"] *, [data-testid="stCaptionContainer"] * { font-family: 'DM Sans', system-ui, sans-serif; }
[data-testid="stMetricValue"], [data-testid="stMetricValue"] * { font-family: 'Sora', sans-serif !important; font-weight: 700; font-size: 1.7rem; letter-spacing: -.02em; }
</style>
"""
CSS = (_CSS.replace("__INK__", INK).replace("__MUTED__", MUTED).replace("__LINE__", LINE)
       .replace("__TEXT__", TEXT).replace("__UP__", UP).replace("__DOWN__", DOWN))


def theme(fig, height=360, legend=True):
    fig.update_layout(
        height=height, margin=dict(l=4, r=8, t=18, b=4), paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        separators=",.", font=dict(family="DM Sans, sans-serif", color=TEXT, size=13), showlegend=legend,
        legend=dict(orientation="h", y=-0.14, x=0, font=dict(size=12, color=MUTED), bgcolor="rgba(0,0,0,0)"),
        hoverlabel=dict(bgcolor=PANEL, bordercolor=LINE, font=dict(color=TEXT, family="DM Sans, sans-serif")))
    fig.update_xaxes(gridcolor="rgba(38,50,74,0.0)", linecolor=LINE, tickfont=dict(color=MUTED), zeroline=False)
    fig.update_yaxes(gridcolor="rgba(38,50,74,0.7)", zeroline=False, tickfont=dict(color=MUTED))
    return fig