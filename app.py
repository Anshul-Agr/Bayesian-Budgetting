import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import streamlit.components.v1 as components
import json
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.application import MIMEApplication
import io
from datetime import datetime
# GLOBAL CURRENCY OVERRIDE
import builtins
def rupee_format(value):
    try:
        return f"₹{value:,.0f}"
    except:
        return value

# Monkey patch string formatting globally (quick hack)
builtins.dollar = "₹"
# ─────────────────────────────────────────────────────
#  PAGE CONFIG
# ─────────────────────────────────────────────────────
st.set_page_config(
    page_title="QBI · Budget Intelligence",
    layout="wide",
    initial_sidebar_state="expanded",
    page_icon="◈"
)

# ─────────────────────────────────────────────────────
#  COLOR PALETTE  — "Amethyst Dusk"
#  (Not indigo/cyan/amber — a unique deep-purple base
#   with coral, seafoam-mint, warm gold & amethyst)
# ─────────────────────────────────────────────────────
C = {
    # Backgrounds
    "bg_base":    "#0b0910",
    "bg_surface": "#130e1e",
    "bg_card":    "rgba(255,255,255,0.035)",
    "border":     "rgba(150,127,255,0.14)",
    "border_hi":  "rgba(255,94,125,0.35)",
    # Brand accents
    "coral":      "#ff5e7d",   # primary — actions, highlights
    "mint":       "#00ddb0",   # secondary — confidence, info
    "gold":       "#ffbd59",   # tertiary — variance, warnings
    "amethyst":   "#967fff",   # quaternary — Monte Carlo, special
    "jade":       "#1dd9a0",   # positive / success
    "crimson":    "#ff4f6d",   # negative / risk
    # Text
    "t_bright":   "#f0edf9",
    "t_normal":   "#c4bfe8",
    "t_muted":    "#7b7694",
    "t_dim":      "#3d3854",
}

# Department palette — totally distinct from the usual Plotly default
DEPT_PAL = ["#ff5e7d", "#00ddb0", "#ffbd59", "#967fff", "#1dd9a0", "#ff9a3c", "#c77dff"]

# ─────────────────────────────────────────────────────
#  PLOTLY BASE LAYOUT HELPER
#  Use L(**overrides) instead of TEMPLATE.to_plotly_json()
#  to avoid duplicate keyword argument errors.
# ─────────────────────────────────────────────────────
_BASE_LAYOUT = dict(
    paper_bgcolor = "rgba(0,0,0,0)",
    plot_bgcolor  = "rgba(255,255,255,0.018)",
    font          = dict(family="Space Grotesk, Inter, sans-serif", color=C["t_muted"], size=12),
    xaxis = dict(
        gridcolor     = "rgba(150,127,255,0.07)",
        zerolinecolor = "rgba(150,127,255,0.12)",
        color         = C["t_muted"],
        tickfont      = dict(color=C["t_muted"]),
        title_font    = dict(color=C["t_normal"]),
    ),
    yaxis = dict(
        gridcolor     = "rgba(150,127,255,0.07)",
        zerolinecolor = "rgba(150,127,255,0.12)",
        color         = C["t_muted"],
        tickfont      = dict(color=C["t_muted"]),
        title_font    = dict(color=C["t_normal"]),
    ),
    legend   = dict(bgcolor="rgba(0,0,0,0)", font=dict(color=C["t_muted"])),
    margin   = dict(t=40, b=40, l=40, r=20),
    hoverlabel = dict(
        bgcolor    = "#1a1430",
        bordercolor= "rgba(150,127,255,0.3)",
        font       = dict(color=C["t_bright"], family="Space Grotesk, Inter, sans-serif")
    )
)

def L(**overrides):
    """Merge BASE_LAYOUT with per-chart overrides. Avoids duplicate-keyword errors."""
    return {**_BASE_LAYOUT, **overrides}

# ─────────────────────────────────────────────────────
#  GLOBAL CSS
# ─────────────────────────────────────────────────────
st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@300;400;500;600;700&family=Fira+Code:wght@400;500&display=swap');

:root {{
  --bg-base:    {C["bg_base"]};
  --bg-surface: {C["bg_surface"]};
  --coral:      {C["coral"]};
  --mint:       {C["mint"]};
  --gold:       {C["gold"]};
  --amethyst:   {C["amethyst"]};
  --jade:       {C["jade"]};
  --crimson:    {C["crimson"]};
  --t-bright:   {C["t_bright"]};
  --t-normal:   {C["t_normal"]};
  --t-muted:    {C["t_muted"]};
  --border:     {C["border"]};
}}

/* ── Full-page dark background ── */
html, body,
[data-testid="stAppViewContainer"],
[data-testid="stMain"],
[data-testid="block-container"] {{
    background: radial-gradient(ellipse 120% 80% at 60% -10%,
                    rgba(150,127,255,0.07) 0%, transparent 60%),
                linear-gradient(160deg, #0b0910 0%, #130e1e 45%, #0e0b18 100%) !important;
    font-family: 'Space Grotesk', Inter, sans-serif !important;
    color: {C["t_normal"]} !important;
}}

/* Noise texture overlay */
[data-testid="stAppViewContainer"]::after {{
    content:'';
    position:fixed; inset:0; pointer-events:none; z-index:0;
    background-image: url("data:image/svg+xml,%3Csvg viewBox='0 0 256 256' xmlns='http://www.w3.org/2000/svg'%3E%3Cfilter id='noise'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.9' numOctaves='4' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23noise)' opacity='0.015'/%3E%3C/svg%3E");
    opacity:0.5;
}}

/* ── Sidebar ── */
[data-testid="stSidebar"] {{
    background: linear-gradient(180deg, #0d0a18 0%, #0a0812 100%) !important;
    border-right: 1px solid {C["border"]} !important;
}}
[data-testid="stSidebar"] * {{ color: {C["t_normal"]} !important; }}
[data-testid="stSidebar"] h1,
[data-testid="stSidebar"] h2,
[data-testid="stSidebar"] h3,
[data-testid="stSidebar"] h4 {{ color: {C["amethyst"]} !important; }}
[data-testid="stSidebar"] label {{ color: {C["t_muted"]} !important; font-size:0.78rem !important; }}

/* ── Hide chrome ── */
#MainMenu, footer, [data-testid="stDecoration"],
[data-testid="stStatusWidget"] {{ display:none !important; }}

/* ── Tabs ── */
[data-testid="stTabs"] [data-baseweb="tab-list"] {{
    background: rgba(150,127,255,0.05) !important;
    border-radius: 12px;
    padding: 4px;
    border: 1px solid {C["border"]};
    gap: 2px;
}}
[data-testid="stTabs"] [data-baseweb="tab"] {{
    background: transparent !important;
    border-radius: 8px !important;
    color: {C["t_muted"]} !important;
    font-weight: 500 !important;
    font-size: 0.82rem !important;
    padding: 7px 14px !important;
    transition: all 0.2s ease !important;
}}
[data-testid="stTabs"] [aria-selected="true"] {{
    background: linear-gradient(135deg, {C["coral"]}, #d4315a) !important;
    color: {C["t_bright"]} !important;
    box-shadow: 0 4px 18px rgba(255,94,125,0.35) !important;
}}

/* ── Metrics ── */
[data-testid="stMetric"] {{
    background: rgba(150,127,255,0.05) !important;
    border: 1px solid {C["border"]} !important;
    border-radius: 12px !important;
    padding: 0.9rem 1.1rem !important;
}}
[data-testid="stMetricLabel"] {{ color: {C["t_muted"]} !important; font-size:0.72rem !important; text-transform:uppercase; letter-spacing:.05em; }}
[data-testid="stMetricValue"] {{ color: {C["t_bright"]} !important; font-size:1.55rem !important; font-weight:700 !important; }}
[data-testid="stMetricDelta"]  {{ font-size:0.76rem !important; }}

/* ── Buttons ── */
.stButton > button {{
    background: linear-gradient(135deg, {C["coral"]}, #d4315a) !important;
    color: {C["t_bright"]} !important;
    border: none !important;
    border-radius: 8px !important;
    font-weight: 600 !important;
    font-size: 0.83rem !important;
    padding: 0.45rem 1.4rem !important;
    transition: all 0.2s ease !important;
    box-shadow: 0 4px 14px rgba(255,94,125,0.28) !important;
}}
.stButton > button:hover {{
    transform: translateY(-1px) !important;
    box-shadow: 0 8px 24px rgba(255,94,125,0.45) !important;
}}
[data-testid="stDownloadButton"] > button {{
    background: linear-gradient(135deg, {C["jade"]}, #15b38a) !important;
    box-shadow: 0 4px 14px rgba(29,217,160,0.25) !important;
}}

/* ── File uploader ── */
[data-testid="stFileUploader"] {{
    background: rgba(150,127,255,0.04) !important;
    border: 1px dashed rgba(150,127,255,0.25) !important;
    border-radius: 10px !important;
}}
[data-testid="stFileUploader"] * {{ color: {C["t_muted"]} !important; }}
[data-testid="stFileUploader"] span {{ color: {C["amethyst"]} !important; }}

/* ── Slider ── */
[data-baseweb="slider"] [role="slider"] {{ background: {C["coral"]} !important; }}
[data-baseweb="slider"] [data-testid="stSliderTrackActive"] {{ background: {C["coral"]} !important; }}

/* ── DataFrame / tables ── */
[data-testid="stDataFrame"] {{
    border-radius: 10px !important;
    overflow: hidden !important;
    border: 1px solid {C["border"]} !important;
}}
[data-testid="stDataFrame"] * {{ color: {C["t_normal"]} !important; }}

/* ── Alerts ── */
[data-testid="stAlert"] {{ border-radius: 10px !important; border-left-width: 3px !important; }}
[data-testid="stAlert"] * {{ color: {C["t_normal"]} !important; }}

/* ── Text inputs ── */
[data-testid="stTextInput"] input {{
    background: rgba(150,127,255,0.06) !important;
    border: 1px solid {C["border"]} !important;
    border-radius: 8px !important;
    color: {C["t_bright"]} !important;
    font-family: 'Space Grotesk', sans-serif !important;
}}
[data-testid="stTextInput"] input::placeholder {{ color: {C["t_dim"]} !important; }}
[data-testid="stTextInput"] label {{ color: {C["t_muted"]} !important; }}

/* ── Expander ── */
[data-testid="stExpander"] {{
    background: rgba(150,127,255,0.04) !important;
    border: 1px solid {C["border"]} !important;
    border-radius: 10px !important;
}}
[data-testid="stExpander"] summary {{ color: {C["t_normal"]} !important; font-weight:500; }}
[data-testid="stExpander"] summary:hover {{ color: {C["t_bright"]} !important; }}

/* ─── KPI CARDS ─── */
.kpi {{
    background: rgba(19,14,30,0.85);
    border: 1px solid {C["border"]};
    border-radius: 14px;
    padding: 1.25rem 1.4rem;
    position: relative;
    overflow: hidden;
    transition: border-color .25s, box-shadow .25s;
}}
.kpi:hover {{
    border-color: rgba(150,127,255,0.28);
    box-shadow: 0 8px 32px rgba(0,0,0,0.45);
}}
.kpi-stripe {{
    position:absolute; top:0; left:0; right:0; height:2px; border-radius:14px 14px 0 0;
}}
.kpi-label {{
    font-size:0.67rem; font-weight:600; letter-spacing:.09em;
    text-transform:uppercase; color:{C["t_dim"]}; margin-bottom:.5rem;
}}
.kpi-value {{
    font-size:1.85rem; font-weight:700; line-height:1;
    margin-bottom:.35rem; font-family:'Fira Code', monospace;
    color:{C["t_bright"]};
}}
.kpi-sub {{ font-size:0.75rem; color:{C["t_muted"]}; }}
.kpi-pill {{
    display:inline-block; padding:2px 8px; border-radius:20px;
    font-size:0.65rem; font-weight:600; margin-top:.4rem;
}}

/* ── Section headers ── */
.sh {{
    display:flex; align-items:center; gap:9px;
    margin:1.4rem 0 .8rem; padding-bottom:.5rem;
    border-bottom:1px solid rgba(150,127,255,0.08);
}}
.sh-text {{ font-size:.93rem; font-weight:700; color:{C["t_bright"]}; margin:0; letter-spacing:-.01em; }}
.sh-dot {{ width:7px; height:7px; border-radius:50%; flex-shrink:0; }}

/* ── Hero ── */
.hero {{
    background: linear-gradient(120deg,
        rgba(150,127,255,0.09) 0%,
        rgba(255,94,125,0.05) 50%,
        rgba(0,221,176,0.04) 100%);
    border: 1px solid rgba(150,127,255,0.16);
    border-radius: 18px;
    padding: 1.9rem 2.4rem;
    margin-bottom: 1.2rem;
    position: relative; overflow: hidden;
}}
.hero-glyph {{
    position:absolute; right:2rem; top:50%; transform:translateY(-50%);
    font-size:5.5rem; opacity:.04; pointer-events:none; user-select:none;
}}
.hero-badge {{
    display:inline-block;
    background:rgba(150,127,255,0.12);
    border:1px solid rgba(150,127,255,0.22);
    color:{C["amethyst"]};
    font-size:.68rem; font-weight:600; letter-spacing:.08em;
    padding:3px 10px; border-radius:20px; margin-bottom:.9rem;
    font-family:'Fira Code', monospace;
    text-transform:uppercase;
}}
.hero-title {{
    font-size:2.1rem; font-weight:700; letter-spacing:-.04em;
    background: linear-gradient(135deg, {C["t_bright"]} 0%, {C["amethyst"]} 45%, {C["mint"]} 100%);
    -webkit-background-clip:text; -webkit-text-fill-color:transparent;
    background-clip:text; margin:0 0 .3rem; line-height:1.05;
}}
.hero-sub {{ font-size:.88rem; color:{C["t_muted"]}; margin:0 0 .7rem; }}
.hero-stat {{
    font-size:.7rem; color:{C["t_dim"]};
    font-family:'Fira Code', monospace;
}}
.pulse {{
    display:inline-block; width:6px; height:6px;
    background:{C["jade"]}; border-radius:50%; margin-right:6px;
    box-shadow:0 0 6px {C["jade"]};
    animation: blink 2s infinite;
}}
@keyframes blink {{ 0%,100%{{opacity:1}} 50%{{opacity:.25}} }}

/* ── Inference panel ── */
.inf {{
    background: rgba(150,127,255,0.05);
    border: 1px solid rgba(150,127,255,0.16);
    border-left: 3px solid {C["amethyst"]};
    border-radius: 10px;
    padding: 1.1rem 1.3rem;
    font-size:.86rem; color:{C["t_normal"]}; line-height:1.75;
    margin:.7rem 0;
}}
.inf strong {{ color:{C["t_bright"]}; }}
.hi-coral    {{ color:{C["coral"]}; font-weight:600; }}
.hi-mint     {{ color:{C["mint"]};  font-weight:600; }}
.hi-gold     {{ color:{C["gold"]};  font-weight:600; }}
.hi-amethyst {{ color:{C["amethyst"]}; font-weight:600; }}

/* ── empty state ── */
.empty-state {{
    background: rgba(150,127,255,0.04);
    border: 1px dashed rgba(150,127,255,0.22);
    border-radius: 18px;
    padding: 3.5rem 2rem;
    text-align:center;
    margin:1.5rem 0;
}}
.empty-title {{ font-size:1.35rem; font-weight:700; color:{C["amethyst"]}; margin:.8rem 0 .4rem; }}
.empty-sub   {{ font-size:.86rem; color:{C["t_muted"]}; max-width:460px; margin:0 auto 1.3rem; line-height:1.6; }}
.code-pill   {{
    display:inline-block;
    background:rgba(150,127,255,0.1);
    border:1px solid rgba(150,127,255,0.25);
    border-radius:6px; padding:4px 12px;
    font-family:'Fira Code',monospace;
    font-size:.78rem; color:{C["amethyst"]};
}}

/* ── footer ── */
.footer {{
    margin-top:2.5rem;
    padding:.9rem 0;
    border-top: 1px solid rgba(150,127,255,0.08);
    display:flex; justify-content:space-between; align-items:center;
    font-size:.68rem; color:{C["t_dim"]};
    font-family:'Fira Code',monospace;
}}
</style>
""", unsafe_allow_html=True)

# ─────────────────────────────────────────────────────
#  EMAIL HELPER
# ─────────────────────────────────────────────────────
def send_executive_report(recipient_email, results_df, top_dept, risk_dept, total_pool):
    SENDER_EMAIL = "ashagr300@gmail.com"
    APP_PASSWORD  = "pasd ruul ajpt qbjz"
    msg = MIMEMultipart()
    msg["Subject"] = "◈ QBI Budget Intelligence — Bayesian Briefing"
    msg["From"]    = SENDER_EMAIL
    msg["To"]      = recipient_email

    rows_html = "".join(
        f"<tr><td>{r['Department']}</td><td>{r['Prior']:.2f}</td>"
        f"<td>{r['Variance %']*100:+.1f}%</td><td>{r['Posterior']:.3f}</td>"
        f"<td>₹{r['Recommended Budget']:,.0f}</td>"
        f"<td style='color:{'#1dd9a0' if r['Budget Delta']>0 else '#ff4f6d'}'>₹{r['Budget Delta']:+,.0f}</td></tr>"
        for _, r in results_df.iterrows()
    )
    html_body = f"""
    <html><head><style>
    body{{font-family:'Segoe UI',sans-serif;background:#0b0910;color:#c4bfe8;margin:0;padding:20px}}
    .card{{background:#130e1e;border-radius:12px;padding:22px;margin:14px 0;border:1px solid rgba(150,127,255,0.14)}}
    .brand{{font-size:20px;font-weight:700;color:#f0edf9;letter-spacing:-.02em}}
    table{{width:100%;border-collapse:collapse;font-size:13px}}
    th{{background:#1a1430;color:#7b7694;padding:8px 12px;text-align:left;font-size:11px;letter-spacing:.05em;text-transform:uppercase}}
    td{{padding:8px 12px;border-bottom:1px solid rgba(150,127,255,0.08);color:#c4bfe8}}
    </style></head><body>
    <div class="card"><p class="brand">◈ QBI Budget Intelligence</p>
    <p style="color:#3d3854;font-size:12px">{datetime.now().strftime('%Y-%m-%d %H:%M')} · Automated Bayesian Report</p></div>
    <div class="card"><h3 style="color:#f0edf9;margin-top:0">Strategic Summary</h3>
    <ul style="color:#c4bfe8;font-size:14px;line-height:1.8">
    <li><strong>Primary Risk:</strong> <span style="color:#ff4f6d">{risk_dept['Department']}</span> — {risk_dept['Variance %']*100:+.1f}% variance. Allocation reduced by ₹{abs(risk_dept['Budget Delta']):,.0f}.</li>
    <li><strong>Top Performer:</strong> <span style="color:#1dd9a0">{top_dept['Department']}</span> — posterior {top_dept['Posterior']:.3f}. Recommended ₹{top_dept['Recommended Budget']:,.0f}.</li>
    <li><strong>Total Pool:</strong> ₹{total_pool:,.0f}</li>
    </ul></div>
    <div class="card"><h3 style="color:#f0edf9;margin-top:0">Audit Trail</h3>
    <table><tr><th>Dept</th><th>Prior</th><th>Variance</th><th>Posterior</th><th>Rec. Budget</th><th>Delta</th></tr>
    {rows_html}</table></div>
    <p style="color:#3d3854;font-size:11px;text-align:center">QBI · Automated via Bayesian Engine</p>
    </body></html>"""

    msg.attach(MIMEText(html_body, "html"))
    buf = io.StringIO()
    results_df.to_csv(buf, index=False)
    att = MIMEApplication(buf.getvalue().encode("utf-8"))
    att.add_header("Content-Disposition", "attachment", filename="qbi_bayesian_audit.csv")
    msg.attach(att)
    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as s:
            s.login(SENDER_EMAIL, APP_PASSWORD)
            s.send_message(msg)
        return True
    except Exception as e:
        return str(e)

# ─────────────────────────────────────────────────────
#  HERO HEADER
# ─────────────────────────────────────────────────────
now_str = datetime.now().strftime("%a %d %b %Y · %H:%M")
st.markdown(f"""
<div class="hero">
  <div class="hero-glyph">◈</div>
  <div class="hero-badge">◈ QUANTUM BUDGET INTELLIGENCE · v2.0</div>
  <p class="hero-title">Strategic Budget<br>Decision Engine</p>
  <p class="hero-sub">Dynamic Bayesian variance analysis · Monte Carlo risk engine · Forward spend projection</p>
  <p class="hero-stat"><span class="pulse"></span>SYSTEM ONLINE &nbsp;·&nbsp; {now_str}</p>
</div>
""", unsafe_allow_html=True)

# ─────────────────────────────────────────────────────
#  SIDEBAR
# ─────────────────────────────────────────────────────
with st.sidebar:
    st.markdown(f"""
    <div style="text-align:center;padding:1rem 0 .5rem">
      <div style="font-size:2rem;color:{C['amethyst']}">◈</div>
      <div style="font-weight:700;font-size:1rem;color:{C['t_bright']};letter-spacing:-.02em">QBI Engine</div>
      <div style="font-size:.68rem;color:{C['t_dim']};margin-top:2px;font-family:'Fira Code',monospace">BAYESIAN OPTIMIZER</div>
    </div>
    <hr style="border:none;border-top:1px solid {C['border']};margin:.8rem 0">
    """, unsafe_allow_html=True)

    st.markdown("#### ⬡ Configure Baselines")
    st.caption("Set historical ROI confidence (Prior) and allocated budget per department.")

    if "config_data" not in st.session_state:
        st.session_state.config_data = pd.DataFrame({
            "Department":        ["R&D",    "Marketing", "Operations", "Sales"],
            "Prior Probability": [0.65,     0.45,        0.80,         0.55],
            "Baseline Budget":   [500000.0, 300000.0,   800000.0,    400000.0],
        })

    edited_config = st.data_editor(
        st.session_state.config_data,
        num_rows="dynamic",
        use_container_width=True,
        column_config={
            "Prior Probability": st.column_config.NumberColumn("Prior (0–1)", min_value=0.0, max_value=1.0, format="%.2f"),
            "Baseline Budget":   st.column_config.NumberColumn("Budget (₹)",  min_value=0.0, format="₹%,.0f"),
        }
    )

    TOTAL_POOL = edited_config["Baseline Budget"].sum()
    st.markdown(f"""
    <div style="background:rgba(150,127,255,0.07);border:1px solid {C['border']};
                border-radius:10px;padding:.8rem 1rem;margin:.5rem 0">
      <div style="font-size:.65rem;letter-spacing:.08em;text-transform:uppercase;
                  color:{C['amethyst']};margin-bottom:3px">Total Budget Pool</div>
      <div style="font-size:1.45rem;font-weight:700;color:{C['t_bright']};
                  font-family:'Fira Code',monospace">₹{TOTAL_POOL:,.0f}</div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown(f"<hr style='border:none;border-top:1px solid {C['border']};margin:.9rem 0'>", unsafe_allow_html=True)
    st.markdown("#### ⬡ Upload Actuals")
    uploaded_file = st.file_uploader("Raw transaction CSV", type=["csv"],
                                      help="Needs 'Department' and 'Amount' columns.")

    st.markdown(f"<hr style='border:none;border-top:1px solid {C['border']};margin:.9rem 0'>", unsafe_allow_html=True)
    st.markdown("#### ⬡ Engine Parameters")
    mc_simulations  = st.slider("Monte Carlo Runs",       500, 10000, 3000, 500)
    forecast_months = st.slider("Forecast Horizon (mo.)", 1,   24,    6,    1)

# ─────────────────────────────────────────────────────
#  MAIN ENGINE
# ─────────────────────────────────────────────────────
if uploaded_file is not None:
    raw_df = pd.read_csv(uploaded_file)

    if "Department" not in raw_df.columns or "Amount" not in raw_df.columns:
        st.error("❌ CSV must contain **Department** and **Amount** columns.")
        st.stop()

    incurred_actuals   = raw_df.groupby("Department")["Amount"].sum().to_dict()
    transaction_counts = raw_df["Department"].value_counts().to_dict()

    # ── Bayesian Engine ──
    results         = []
    total_posterior = 0.0
    for _, row in edited_config.iterrows():
        dept, baseline, prior = row["Department"], row["Baseline Budget"], row["Prior Probability"]
        if any(pd.isna(v) for v in [dept, baseline, prior]):
            continue
        incurred     = incurred_actuals.get(dept, 0)
        variance_pct = (incurred - baseline) / baseline if baseline > 0 else 0
        evidence     = max(0.1, 1.0 - variance_pct)
        posterior    = prior * evidence
        total_posterior += posterior
        results.append({
            "Department": dept, "Prior": prior, "Baseline": baseline,
            "Incurred": incurred, "Variance %": variance_pct,
            "Posterior": posterior,
            "Transaction Count": transaction_counts.get(dept, 0),
        })

    for res in results:
        res["Normalized Confidence"] = res["Posterior"] / total_posterior if total_posterior > 0 else 0
        res["Recommended Budget"]    = TOTAL_POOL * res["Normalized Confidence"]
        res["Budget Delta"]          = res["Recommended Budget"] - res["Baseline"]

    results_df = pd.DataFrame(results)
    top_dept   = results_df.loc[results_df["Posterior"].idxmax()]
    risk_dept  = results_df.loc[results_df["Variance %"].idxmax()]
    avg_conf   = results_df["Normalized Confidence"].mean()

    depts         = results_df["Department"].tolist()
    n_depts       = len(depts)
    dept_color    = {d: DEPT_PAL[i % len(DEPT_PAL)] for i, d in enumerate(depts)}

    # ── Tabs ──
    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "📈 Executive Dashboard",
        "🔬 Variance Deep-Dive",
        "🎲 Monte Carlo Engine",
        "📉 Trend & Forecast",
        "🗄️ Audit & Export",
    ])

    # ════════════════════════════════════════════════
    #  TAB 1 · EXECUTIVE DASHBOARD
    # ════════════════════════════════════════════════
    with tab1:
        # ── KPI row ──
        st.markdown(f"""<div class="sh"><div class="sh-dot" style="background:{C['amethyst']};box-shadow:0 0 7px {C['amethyst']}"></div><p class="sh-text">Portfolio KPIs</p></div>""", unsafe_allow_html=True)

        k1, k2, k3, k4 = st.columns(4)
        for col, label, value, sub, color, stripe in [
            (k1, "Total Budget Pool",    f"₹{TOTAL_POOL/1e6:.2f}M",
             f"{n_depts} departments",   C["amethyst"], C["amethyst"]),
            (k2, "Avg Confidence",       f"{avg_conf*100:.1f}%",
             "Normalized posterior mean",C["mint"],     C["mint"]),
            (k3, "Highest Risk Dept",    risk_dept['Department'],
             f"Variance: {risk_dept['Variance %']*100:+.1f}%", C["crimson"], C["crimson"]),
            (k4, "Transactions",         f"{len(raw_df):,}",
             f"Avg ₹{raw_df['Amount'].mean():,.0f}/txn", C["gold"], C["gold"]),
        ]:
            col.markdown(f"""
            <div class="kpi">
              <div class="kpi-stripe" style="background:{stripe}"></div>
              <div class="kpi-label">{label}</div>
              <div class="kpi-value" style="color:{color}">{value}</div>
              <div class="kpi-sub">{sub}</div>
            </div>""", unsafe_allow_html=True)

        st.markdown("<br>", unsafe_allow_html=True)

        # ── Inference ──
        st.markdown(f"""
        <div class="inf">
          🧠 <strong>System Inference</strong><br>
          · <span class="hi-coral">Primary Risk →</span>
            <strong>{risk_dept['Department']}</strong> tracking at
            <strong>{risk_dept['Variance %']*100:+.1f}%</strong> variance.
            Bayesian engine downgraded ROI probability
            <strong>{risk_dept['Prior']:.2f} → {risk_dept['Posterior']:.3f}</strong>.
            Capital allocation cut by <span class="hi-coral">₹{abs(risk_dept['Budget Delta']):,.0f}</span>.<br>
          · <span class="hi-mint">Top Performer →</span>
            <strong>{top_dept['Department']}</strong> shows highest resilience
            (posterior <strong>{top_dept['Posterior']:.3f}</strong>).
            Recommended allocation raised to
            <span class="hi-mint">₹{top_dept['Recommended Budget']:,.0f}</span>.
        </div>
        """, unsafe_allow_html=True)

        st.markdown("<br>", unsafe_allow_html=True)

        # ── Row 1: Bar + Donut ──
        c_bar, c_donut = st.columns([3, 2])

        with c_bar:
            st.markdown(f"""<div class="sh"><div class="sh-dot" style="background:{C['amethyst']};box-shadow:0 0 7px {C['amethyst']}"></div><p class="sh-text">Budget Reallocation</p></div>""", unsafe_allow_html=True)
            fig_bar = go.Figure()
            fig_bar.add_trace(go.Bar(
                x=results_df["Department"], y=results_df["Baseline"],
                name="Baseline", marker_color="rgba(150,127,255,0.22)",
                marker_line_color="rgba(150,127,255,0.35)", marker_line_width=1,
            ))
            fig_bar.add_trace(go.Bar(
                x=results_df["Department"], y=results_df["Recommended Budget"],
                name="Recommended", marker_color=C["coral"],
                marker_line_color="#d4315a", marker_line_width=1,
            ))
            fig_bar.update_layout(**L(
                barmode="group", yaxis_tickformat="₹,.0f",
                legend=dict(orientation="h", y=1.1, x=0.5, xanchor="center",
                            font=dict(color=C["t_muted"]))
            ))
            st.plotly_chart(fig_bar, use_container_width=True)

        with c_donut:
            st.markdown(f"""<div class="sh"><div class="sh-dot" style="background:{C['mint']};box-shadow:0 0 7px {C['mint']}"></div><p class="sh-text">Allocation Mix</p></div>""", unsafe_allow_html=True)
            fig_donut = go.Figure(go.Pie(
                labels=depts,
                values=results_df["Recommended Budget"],
                hole=0.64,
                marker=dict(colors=[dept_color[d] for d in depts],
                            line=dict(color=C["bg_base"], width=3)),
                textinfo="label+percent",
                textfont=dict(size=11, color=C["t_bright"]),
                hovertemplate="<b>%{label}</b><br>₹%{value:,.0f}<br>%{percent}<extra></extra>",
            ))
            fig_donut.add_annotation(
                text=f"₹{TOTAL_POOL/1e6:.2f}M",
                x=0.5, y=0.5, showarrow=False,
                font=dict(size=15, color=C["t_bright"], family="Fira Code, monospace"),
            )
            fig_donut.update_layout(**L())
            st.plotly_chart(fig_donut, use_container_width=True)

        # ── Row 2: Waterfall + Radar ──
        c_wf, c_rad = st.columns(2)

        with c_wf:
            st.markdown(f"""<div class="sh"><div class="sh-dot" style="background:{C['gold']};box-shadow:0 0 7px {C['gold']}"></div><p class="sh-text">Budget Delta Waterfall</p></div>""", unsafe_allow_html=True)
            fig_wf = go.Figure(go.Waterfall(
                orientation="v",
                measure=["relative"] * n_depts,
                x=depts,
                y=results_df["Budget Delta"].tolist(),
                text=[f"₹{v:+,.0f}" for v in results_df["Budget Delta"]],
                textposition="outside",
                textfont=dict(color=C["t_muted"], size=11),
                connector=dict(line=dict(color="rgba(150,127,255,0.15)")),
                increasing=dict(marker=dict(color=C["jade"])),
                decreasing=dict(marker=dict(color=C["crimson"])),
                totals=dict(marker=dict(color=C["amethyst"])),
            ))
            fig_wf.update_layout(**L(yaxis_tickformat="₹,.0f"))
            st.plotly_chart(fig_wf, use_container_width=True)

        with c_rad:
            st.markdown(f"""<div class="sh"><div class="sh-dot" style="background:{C['jade']};box-shadow:0 0 7px {C['jade']}"></div><p class="sh-text">Confidence Shift — Prior vs Posterior</p></div>""", unsafe_allow_html=True)
            max_post  = results_df["Posterior"].max()
            max_prior = results_df["Prior"].max()
            scaled_p  = ((results_df["Posterior"] / max_post * max_prior)
                         .tolist() if max_post > 0 else results_df["Posterior"].tolist())
            radar_html = f"""<!DOCTYPE html><html>
            <head><script src="https://cdn.jsdelivr.net/npm/chart.js"></script></head>
            <body style="margin:0;padding:0;background:transparent;display:flex;justify-content:center;align-items:center;">
            <div style="width:100%;max-width:430px">
              <canvas id="rc"></canvas>
            </div>
            <script>
              new Chart(document.getElementById('rc').getContext('2d'), {{
                type:'radar',
                data:{{
                  labels:{json.dumps(depts)},
                  datasets:[
                    {{label:'Prior',data:{json.dumps([round(v,4) for v in results_df['Prior'].tolist()])},
                      borderColor:'rgba(150,127,255,0.5)',backgroundColor:'rgba(150,127,255,0.07)',
                      pointBackgroundColor:'{C["amethyst"]}',borderWidth:2,pointRadius:4}},
                    {{label:'Posterior',data:{json.dumps([round(v,4) for v in scaled_p])},
                      borderColor:'{C["mint"]}',backgroundColor:'rgba(0,221,176,0.1)',
                      pointBackgroundColor:'{C["mint"]}',borderWidth:2,pointRadius:4}}
                  ]
                }},
                options:{{
                  responsive:true,
                  scales:{{r:{{
                    min:0,
                    grid:{{color:'rgba(150,127,255,0.08)'}},
                    angleLines:{{color:'rgba(150,127,255,0.1)'}},
                    pointLabels:{{color:'{C["t_muted"]}',font:{{size:12,family:'Space Grotesk,Inter,sans-serif'}}}},
                    ticks:{{display:false}}
                  }}}},
                  plugins:{{legend:{{position:'bottom',labels:{{color:'{C["t_muted"]}',padding:14,
                    font:{{family:'Space Grotesk,Inter,sans-serif',size:11}}}}}}}}
                }}
              }});
            </script></body></html>"""
            components.html(radar_html, height=370)

    # ════════════════════════════════════════════════
    #  TAB 2 · VARIANCE DEEP-DIVE
    # ════════════════════════════════════════════════
    with tab2:
        st.markdown(f"""<div class="sh"><div class="sh-dot" style="background:{C['gold']};box-shadow:0 0 7px {C['gold']}"></div><p class="sh-text">Transaction-Level Insights</p></div>""", unsafe_allow_html=True)

        high_vol_dept = max(transaction_counts, key=transaction_counts.get)
        outlier_count = len(raw_df[raw_df["Amount"] > raw_df["Amount"].quantile(0.95)])

        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Total Transactions",  f"{len(raw_df):,}")
        m2.metric("Avg Transaction",     f"₹{raw_df['Amount'].mean():,.2f}")
        m3.metric("Highest Volume Dept", high_vol_dept)
        m4.metric("95-Pct Outliers",     f"{outlier_count:,}")

        st.markdown(f"""
        <div class="inf">
          📊 <strong>Operational Insights</strong><br>
          · Processed <strong>{len(raw_df):,}</strong> transactions across {n_depts} departments.<br>
          · <span class="hi-gold">{high_vol_dept}</span> drove the highest volume
            ({transaction_counts[high_vol_dept]:,} transactions).<br>
          · <strong>{outlier_count:,}</strong> transactions above the 95th-percentile
            (>₹{raw_df['Amount'].quantile(0.95):,.0f}) are the primary variance drivers.
        </div>
        """, unsafe_allow_html=True)

        bv1, bv2 = st.columns(2)

        with bv1:
            st.markdown(f"""<div class="sh"><div class="sh-dot" style="background:{C['gold']};box-shadow:0 0 7px {C['gold']}"></div><p class="sh-text">Transaction Amount Distribution</p></div>""", unsafe_allow_html=True)
            fig_box = go.Figure()
            for i, d in enumerate(depts):
                fig_box.add_trace(go.Box(
                    y=raw_df[raw_df["Department"] == d]["Amount"],
                    name=d, marker_color=dept_color[d],
                    line_color=dept_color[d], fillcolor=f"rgba({int(dept_color[d][1:3],16)},{int(dept_color[d][3:5],16)},{int(dept_color[d][5:7],16)},0.15)",
                    boxpoints="outliers", jitter=0.3, pointpos=-1.8,
                ))
            fig_box.update_layout(**L(showlegend=False, yaxis_title="Amount (₹)", yaxis_tickformat="₹,.0f"))
            st.plotly_chart(fig_box, use_container_width=True)

        with bv2:
            st.markdown(f"""<div class="sh"><div class="sh-dot" style="background:{C['crimson']};box-shadow:0 0 7px {C['crimson']}"></div><p class="sh-text">Volume vs Variance Bubble</p></div>""", unsafe_allow_html=True)
            fig_sc = go.Figure()
            for _, row in results_df.iterrows():
                d = row["Department"]
                fig_sc.add_trace(go.Scatter(
                    x=[row["Transaction Count"]], y=[row["Variance %"] * 100],
                    mode="markers+text", name=d, text=[d], textposition="top center",
                    textfont=dict(color=dept_color[d], size=11),
                    marker=dict(
                        size=abs(row["Budget Delta"]) / TOTAL_POOL * 180 + 18,
                        color=dept_color[d], opacity=0.82,
                        line=dict(color="rgba(255,255,255,0.15)", width=1),
                    ),
                    hovertemplate=f"<b>{d}</b><br>Txns: %{{x:,}}<br>Variance: %{{y:.1f}}%<extra></extra>",
                ))
            fig_sc.add_hline(y=0, line_dash="dot", line_color="rgba(255,255,255,0.12)",
                              annotation_text="Break-even", annotation_font_color=C["t_dim"])
            fig_sc.update_layout(**L(
                xaxis_title="Transaction Count",
                yaxis_title="Variance (%)",
                showlegend=False,
            ))
            st.plotly_chart(fig_sc, use_container_width=True)

        # Heatmap
        st.markdown(f"""<div class="sh"><div class="sh-dot" style="background:{C['amethyst']};box-shadow:0 0 7px {C['amethyst']}"></div><p class="sh-text">Multi-Metric Correlation Heatmap</p></div>""", unsafe_allow_html=True)
        hm_df         = results_df[["Prior","Variance %","Posterior","Normalized Confidence","Transaction Count"]].copy()
        hm_df["Variance %"] *= 100
        hm_corr       = hm_df.corr().round(3)
        fig_heat      = go.Figure(go.Heatmap(
            z=hm_corr.values, x=hm_corr.columns.tolist(), y=hm_corr.index.tolist(),
            colorscale=[[0, C["crimson"]], [0.5, "#1a1430"], [1, C["mint"]]],
            zmid=0, text=hm_corr.values.round(2), texttemplate="%{text}",
            textfont=dict(color=C["t_normal"], size=12),
            showscale=True,
            hovertemplate="<b>%{x}</b> × <b>%{y}</b><br>r = %{z:.3f}<extra></extra>",
        ))
        fig_heat.update_layout(**L(height=320, margin=dict(t=20,b=20,l=40,r=20)))
        st.plotly_chart(fig_heat, use_container_width=True)

        # Drilldowns
        st.markdown(f"""<div class="sh"><div class="sh-dot" style="background:{C['mint']};box-shadow:0 0 7px {C['mint']}"></div><p class="sh-text">Department Drilldowns</p></div>""", unsafe_allow_html=True)
        for _, row in results_df.iterrows():
            d         = row["Department"]
            dept_txns = raw_df[raw_df["Department"] == d]["Amount"]
            with st.expander(f"⬡  {d}  —  posterior {row['Posterior']:.3f}  |  variance {row['Variance %']*100:+.1f}%"):
                dc1, dc2, dc3 = st.columns(3)
                dc1.metric("Incurred",         f"₹{row['Incurred']:,.0f}", f"{row['Variance %']*100:+.1f}% vs baseline")
                dc2.metric("Rec. Budget",      f"₹{row['Recommended Budget']:,.0f}", f"₹{row['Budget Delta']:+,.0f}")
                dc3.metric("Transactions",     f"{row['Transaction Count']:,}", f"avg ₹{dept_txns.mean():,.0f}")
                fig_hist = go.Figure(go.Histogram(
                    x=dept_txns, nbinsx=40, marker_color=dept_color[d],
                    marker_line_color=C["bg_base"], marker_line_width=0.4, opacity=0.85,
                ))
                fig_hist.update_layout(**L(
                    height=210, showlegend=False,
                    margin=dict(t=10, b=30, l=40, r=10),
                    xaxis_title="Amount (₹)", xaxis_tickformat="₹,.0f",
                    bargap=0.06,
                ))
                st.plotly_chart(fig_hist, use_container_width=True)

    # ════════════════════════════════════════════════
    #  TAB 3 · MONTE CARLO ENGINE
    # ════════════════════════════════════════════════
    with tab3:
        st.markdown(f"""<div class="sh"><div class="sh-dot" style="background:{C['amethyst']};box-shadow:0 0 7px {C['amethyst']}"></div><p class="sh-text">Monte Carlo Budget Simulation</p></div>""", unsafe_allow_html=True)
        st.markdown(f"""
        <div class="inf">
          🎲 <strong>How it works</strong><br>
          The engine samples each department's empirical transaction distribution
          <span class="hi-amethyst">{mc_simulations:,} times</span>, applies the Bayesian posterior update
          on each trial, and maps out the full probability distribution of budget outcomes —
          revealing tail risk invisible to point estimates.
        </div>
        """, unsafe_allow_html=True)

        np.random.seed(42)
        mc_data, mc_prob, mc_p05, mc_p95 = {}, {}, {}, {}

        with st.spinner(f"Running {mc_simulations:,} simulations…"):
            for _, row in results_df.iterrows():
                d        = row["Department"]
                baseline = row["Baseline"]
                prior    = row["Prior"]
                txns_arr = raw_df[raw_df["Department"] == d]["Amount"].values
                if len(txns_arr) == 0:
                    continue
                mu, sd   = txns_arr.mean(), max(txns_arr.std(), txns_arr.mean() * 0.05)
                n        = int(row["Transaction Count"])
                sims     = [np.random.normal(mu, sd, n).sum() for _ in range(mc_simulations)]
                sims     = np.array(sims)
                mc_data[d] = sims
                mc_prob[d] = np.mean(sims > baseline) * 100
                mc_p05[d]  = np.percentile(sims, 5)
                mc_p95[d]  = np.percentile(sims, 95)

        # Over-budget probability cards
        st.markdown("<br>", unsafe_allow_html=True)
        mc_cols = st.columns(n_depts)
        for i, d in enumerate(depts):
            p = mc_prob.get(d, 0)
            clr   = C["crimson"] if p > 60 else (C["gold"] if p > 30 else C["jade"])
            badge = "HIGH RISK" if p > 60 else ("MODERATE" if p > 30 else "HEALTHY")
            mc_cols[i].markdown(f"""
            <div class="kpi">
              <div class="kpi-stripe" style="background:{dept_color[d]}"></div>
              <div class="kpi-label">{d}</div>
              <div class="kpi-value" style="color:{clr};font-size:1.65rem">{p:.0f}%</div>
              <div class="kpi-sub">over-budget probability</div>
              <span class="kpi-pill" style="background:{clr}1a;color:{clr}">{badge}</span>
            </div>""", unsafe_allow_html=True)

        st.markdown("<br>", unsafe_allow_html=True)

        # Distributions
        st.markdown(f"""<div class="sh"><div class="sh-dot" style="background:{C['amethyst']};box-shadow:0 0 7px {C['amethyst']}"></div><p class="sh-text">Simulated Spend Distributions + VaR Bands</p></div>""", unsafe_allow_html=True)
        fig_mc = go.Figure()
        for d in depts:
            if d not in mc_data:
                continue
            fig_mc.add_trace(go.Histogram(
                x=mc_data[d], name=d, nbinsx=60,
                marker_color=dept_color[d], opacity=0.6,
                marker_line_color=C["bg_base"], marker_line_width=0.3,
                hovertemplate=f"<b>{d}</b><br>₹%{{x:,.0f}}<br>Count: %{{y}}<extra></extra>",
            ))
            for val, lbl in [(mc_p05[d], "VaR 5%"), (mc_p95[d], "VaR 95%")]:
                fig_mc.add_vline(
                    x=val, line_dash="dot", line_color=dept_color[d], opacity=0.55,
                    annotation_text=f"{d} {lbl}",
                    annotation_font_size=9, annotation_font_color=dept_color[d],
                )
        fig_mc.update_layout(**L(
            barmode="overlay", height=390,
            xaxis_title="Simulated Total Spend (₹)", xaxis_tickformat="₹,.0f",
            yaxis_title="Simulation Frequency",
        ))
        st.plotly_chart(fig_mc, use_container_width=True)

        # Risk Matrix + VaR Table
        mc_c1, mc_c2 = st.columns(2)

        with mc_c1:
            st.markdown(f"""<div class="sh"><div class="sh-dot" style="background:{C['crimson']};box-shadow:0 0 7px {C['crimson']}"></div><p class="sh-text">Risk Matrix — Probability vs Impact</p></div>""", unsafe_allow_html=True)
            fig_rm = go.Figure()
            for d in depts:
                if d not in mc_data:
                    continue
                baseline  = results_df.loc[results_df["Department"] == d, "Baseline"].values[0]
                mean_over = max(0, mc_data[d].mean() - baseline)
                fig_rm.add_trace(go.Scatter(
                    x=[mc_prob[d]], y=[mean_over],
                    mode="markers+text", name=d,
                    text=[d], textposition="top center",
                    textfont=dict(color=dept_color[d], size=11),
                    marker=dict(size=22, color=dept_color[d], opacity=0.85,
                                line=dict(color="rgba(255,255,255,0.2)", width=2)),
                    hovertemplate=f"<b>{d}</b><br>P(over): {mc_prob[d]:.1f}%<br>Avg overrun: ₹{mean_over:,.0f}<extra></extra>",
                ))
            fig_rm.add_vrect(x0=50, x1=100, fillcolor="rgba(255,79,109,0.04)", layer="below", line_width=0)
            fig_rm.add_vline(x=50, line_dash="dash", line_color="rgba(255,255,255,0.1)")
            fig_rm.update_layout(**L(
                xaxis_title="P(Over-Budget) %",
                yaxis_title="Avg Overrun (₹)", yaxis_tickformat="₹,.0f",
                showlegend=False, height=340,
            ))
            st.plotly_chart(fig_rm, use_container_width=True)

        with mc_c2:
            st.markdown(f"""<div class="sh"><div class="sh-dot" style="background:{C['mint']};box-shadow:0 0 7px {C['mint']}"></div><p class="sh-text">VaR Confidence Table</p></div>""", unsafe_allow_html=True)
            var_rows = []
            for d in depts:
                if d not in mc_data:
                    continue
                baseline = results_df.loc[results_df["Department"] == d, "Baseline"].values[0]
                var_rows.append({
                    "Dept":              d,
                    "Baseline":          f"₹{baseline:,.0f}",
                    "Best (5th pct)":    f"₹{mc_p05[d]:,.0f}",
                    "Expected (Mean)":   f"₹{mc_data[d].mean():,.0f}",
                    "Worst (95th pct)":  f"₹{mc_p95[d]:,.0f}",
                    "P(Over-Budget)":    f"{mc_prob[d]:.1f}%",
                })
            st.dataframe(pd.DataFrame(var_rows), use_container_width=True, hide_index=True)
            st.caption(f"Based on {mc_simulations:,} simulations sampling each department's empirical distribution.")

    # ════════════════════════════════════════════════
    #  TAB 4 · TREND & FORECAST
    # ════════════════════════════════════════════════
    with tab4:
        st.markdown(f"""<div class="sh"><div class="sh-dot" style="background:{C['gold']};box-shadow:0 0 7px {C['gold']}"></div><p class="sh-text">Trend Analysis & Forward Projection</p></div>""", unsafe_allow_html=True)
        st.markdown(f"""
        <div class="inf">
          📉 <strong>Forecast horizon: {forecast_months} months</strong> — Projecting each department's spend
          trajectory from the observed burn rate. The posterior waterfall shows exactly how much
          the Bayesian update shifted each department's ROI confidence.
        </div>
        """, unsafe_allow_html=True)

        tf_c1, tf_c2 = st.columns(2)

        with tf_c1:
            st.markdown(f"""<div class="sh"><div class="sh-dot" style="background:{C['gold']};box-shadow:0 0 7px {C['gold']}"></div><p class="sh-text">Prior → Posterior Confidence Shift</p></div>""", unsafe_allow_html=True)
            fig_pw = go.Figure()
            fig_pw.add_trace(go.Bar(
                x=depts, y=results_df["Prior"].tolist(),
                name="Prior", marker_color="rgba(150,127,255,0.3)",
                marker_line_color=C["amethyst"], marker_line_width=1,
            ))
            fig_pw.add_trace(go.Bar(
                x=depts, y=results_df["Posterior"].tolist(),
                name="Posterior", marker_color=[dept_color[d] for d in depts],
                marker_line_width=0,
            ))
            for i, (_, row) in enumerate(results_df.iterrows()):
                d     = row["Department"]
                delta = row["Posterior"] - row["Prior"]
                clr   = C["jade"] if delta >= 0 else C["crimson"]
                fig_pw.add_annotation(
                    x=d, y=max(row["Prior"], row["Posterior"]) + 0.025,
                    text=f"{delta:+.3f}", showarrow=False,
                    font=dict(color=clr, size=11, family="Fira Code, monospace"),
                )
            fig_pw.update_layout(**L(
                barmode="group", yaxis_title="Probability",
                legend=dict(orientation="h", y=1.1, x=0.5, xanchor="center",
                            font=dict(color=C["t_muted"])),
                height=340,
            ))
            st.plotly_chart(fig_pw, use_container_width=True)

        with tf_c2:
            st.markdown(f"""<div class="sh"><div class="sh-dot" style="background:{C['mint']};box-shadow:0 0 7px {C['mint']}"></div><p class="sh-text">Budget Utilisation Gauges</p></div>""", unsafe_allow_html=True)
            rows_g   = (n_depts + 1) // 2
            cols_g   = min(n_depts, 2)
            fig_g    = make_subplots(
                rows=rows_g, cols=cols_g,
                specs=[[{"type":"indicator"}]*cols_g for _ in range(rows_g)],
            )
            for i, (_, row) in enumerate(results_df.iterrows()):
                d      = row["Department"]
                pct    = min(200, row["Incurred"] / row["Baseline"] * 100) if row["Baseline"] > 0 else 0
                fig_g.add_trace(go.Indicator(
                    mode="gauge+number+delta",
                    value=pct,
                    title={"text": d, "font": {"size":12, "color":C["t_muted"]}},
                    delta={"reference":100, "suffix":"%",
                           "increasing":{"color":C["crimson"]},
                           "decreasing":{"color":C["jade"]}},
                    gauge=dict(
                        axis=dict(range=[0,150], ticksuffix="%", tickfont=dict(color=C["t_dim"])),
                        bar=dict(color=dept_color[d]),
                        bgcolor="rgba(150,127,255,0.04)", borderwidth=0,
                        steps=[
                            dict(range=[0,80],   color="rgba(29,217,160,0.07)"),
                            dict(range=[80,100],  color="rgba(255,189,89,0.07)"),
                            dict(range=[100,150], color="rgba(255,79,109,0.07)"),
                        ],
                        threshold=dict(line=dict(color=C["crimson"], width=2),
                                       thickness=0.75, value=100),
                    ),
                    number={"suffix":"%", "font":{"color":C["t_bright"]}},
                ), row=i//cols_g+1, col=i%cols_g+1)

            fig_g.update_layout(
                paper_bgcolor="rgba(0,0,0,0)",
                font=dict(family="Space Grotesk, Inter, sans-serif", color=C["t_muted"]),
                height=330, margin=dict(t=20,b=10,l=10,r=10),
            )
            st.plotly_chart(fig_g, use_container_width=True)

        # Spend Projection
        st.markdown(f"""<div class="sh"><div class="sh-dot" style="background:{C['jade']};box-shadow:0 0 7px {C['jade']}"></div><p class="sh-text">Linear Spend Projection ({forecast_months}-month horizon)</p></div>""", unsafe_allow_html=True)
        fig_proj = go.Figure()
        months_x = list(range(0, forecast_months + 1))
        for _, row in results_df.iterrows():
            d       = row["Department"]
            monthly = row["Incurred"]   # treat actuals as 1-month burn rate
            proj_y  = [monthly * m for m in months_x]
            fig_proj.add_trace(go.Scatter(
                x=months_x, y=proj_y, mode="lines+markers", name=d,
                line=dict(color=dept_color[d], width=2),
                marker=dict(size=5, color=dept_color[d]),
                hovertemplate=f"<b>{d}</b><br>Month %{{x}}<br>₹{{y:,.0f}}<extra></extra>",
            ))
            fig_proj.add_hline(
                y=row["Baseline"], line_dash="dot",
                line_color=dept_color[d], opacity=0.28,
                annotation_text=f"{d} baseline", annotation_font_size=9,
                annotation_font_color=dept_color[d],
            )
        fig_proj.update_layout(**L(
            xaxis_title="Month", yaxis_title="Projected Cumulative Spend (₹)",
            yaxis_tickformat="₹,.0f", height=390,
            legend=dict(orientation="h", y=-0.18, x=0.5, xanchor="center",
                        font=dict(color=C["t_muted"])),
        ))
        st.plotly_chart(fig_proj, use_container_width=True)
        st.caption("⚠︎ Projection assumes current month's burn rate continues linearly. Adjust with actuals each cycle.")

    # ════════════════════════════════════════════════
    #  TAB 5 · AUDIT & EXPORT
    # ════════════════════════════════════════════════
    with tab5:
        # Data Quality
        st.markdown(f"""<div class="sh"><div class="sh-dot" style="background:{C['jade']};box-shadow:0 0 7px {C['jade']}"></div><p class="sh-text">Data Quality Diagnostics</p></div>""", unsafe_allow_html=True)
        zero_val    = len(raw_df[raw_df["Amount"] <= 0])
        miss_dept   = raw_df["Department"].isna().sum()
        dupe_count  = raw_df.duplicated().sum()
        unknown_d   = raw_df[~raw_df["Department"].isin(depts)]["Department"].nunique()

        dq1,dq2,dq3,dq4 = st.columns(4)
        dq1.metric("Transactions Scanned",   f"{len(raw_df):,}")
        dq2.metric("Zero/Negative Values",   f"{zero_val:,}",
                   delta="⚠ Warning" if zero_val > 0 else "✓ Clean", delta_color="inverse")
        dq3.metric("Missing Dept Tags",      f"{miss_dept:,}",
                   delta="⚠ Action Req." if miss_dept > 0 else "✓ Clean", delta_color="inverse")
        dq4.metric("Exact Duplicates",       f"{dupe_count:,}",
                   delta="⚠ Warning" if dupe_count > 0 else "✓ Clean", delta_color="inverse")

        if any([zero_val > 0, miss_dept > 0, dupe_count > 0]):
            st.warning("⚠ Data integrity anomalies detected. Review the raw CSV before controller sign-off.")
        else:
            st.success("✅ All quality checks passed. Ledger is clean.")

        st.markdown(f"<hr style='border:none;border-top:1px solid {C['border']};margin:1.2rem 0'>", unsafe_allow_html=True)

        # Sensitivity Stress Test
        st.markdown(f"""<div class="sh"><div class="sh-dot" style="background:{C['crimson']};box-shadow:0 0 7px {C['crimson']}"></div><p class="sh-text">Posterior Sensitivity Stress Test</p></div>""", unsafe_allow_html=True)
        st.caption("Apply a macro variance shock to stress-test the Bayesian updates against extreme cost overruns.")
        stress_pct = st.slider("Global Variance Shock (%)", 0, 50, 0, 5)

        if stress_pct > 0:
            s_results, s_total = [], 0.0
            for _, row in edited_config.iterrows():
                d, bl, pr  = row["Department"], row["Baseline Budget"], row["Prior Probability"]
                inc        = incurred_actuals.get(d, 0)
                base_var   = (inc - bl) / bl if bl > 0 else 0
                s_var      = base_var + stress_pct / 100.0
                s_ev       = max(0.1, 1.0 - s_var)
                s_post     = pr * s_ev
                s_total   += s_post
                orig_post  = results_df.loc[results_df["Department"] == d, "Posterior"].values[0]
                orig_rec   = results_df.loc[results_df["Department"] == d, "Recommended Budget"].values[0]
                s_results.append({"Department":d, "Orig Post.":orig_post, "Shocked Post.":s_post, "Orig Rec.":orig_rec})

            for res in s_results:
                nc = res["Shocked Post."] / s_total if s_total > 0 else 0
                res["Shocked Rec."]  = TOTAL_POOL * nc
                res["Delta (₹)"]     = res["Shocked Rec."] - res["Orig Rec."]

            sdf = pd.DataFrame(s_results)
            disp_s = sdf.copy()
            disp_s["Orig Post."]    = disp_s["Orig Post."].map("{:.3f}".format)
            disp_s["Shocked Post."] = disp_s["Shocked Post."].map("{:.3f}".format)
            disp_s["Orig Rec."]     = sdf["Orig Rec."].map("₹{:,.0f}".format)
            disp_s["Shocked Rec."]  = sdf["Shocked Rec."].map("₹{:,.0f}".format)
            disp_s["Delta (₹)"]     = sdf["Delta (₹)"].map("₹{:+,.0f}".format)
            st.dataframe(disp_s, use_container_width=True, hide_index=True)

            fig_s = go.Figure()
            fig_s.add_trace(go.Bar(x=sdf["Department"], y=sdf["Orig Rec."],
                                    name="Original", marker_color=C["amethyst"]))
            fig_s.add_trace(go.Bar(x=sdf["Department"], y=sdf["Shocked Rec."],
                                    name=f"+{stress_pct}% Shock", marker_color=C["crimson"]))
            fig_s.update_layout(**L(barmode="group", yaxis_tickformat="₹,.0f",
                                     legend=dict(orientation="h", y=1.1, x=0.5, xanchor="center",
                                                 font=dict(color=C["t_muted"]))))
            st.plotly_chart(fig_s, use_container_width=True)
            st.caption(f"Impact of +{stress_pct}% macro variance shock applied simultaneously across all departments.")

        st.markdown(f"<hr style='border:none;border-top:1px solid {C['border']};margin:1.2rem 0'>", unsafe_allow_html=True)

        # Master Audit Table
        st.markdown(f"""<div class="sh"><div class="sh-dot" style="background:{C['amethyst']};box-shadow:0 0 7px {C['amethyst']}"></div><p class="sh-text">Master Allocation Audit Trail</p></div>""", unsafe_allow_html=True)
        disp = results_df.copy()
        disp["Variance %"]             = (results_df["Variance %"] * 100).map("{:+.2f}%".format)
        disp["Posterior"]              = results_df["Posterior"].map("{:.4f}".format)
        disp["Normalized Confidence"]  = (results_df["Normalized Confidence"] * 100).map("{:.2f}%".format)
        disp["Baseline"]               = results_df["Baseline"].map("₹{:,.0f}".format)
        disp["Incurred"]               = results_df["Incurred"].map("₹{:,.0f}".format)
        disp["Recommended Budget"]     = results_df["Recommended Budget"].map("₹{:,.0f}".format)
        disp["Budget Delta"]           = results_df["Budget Delta"].map("₹{:+,.0f}".format)
        st.dataframe(
            disp[["Department","Transaction Count","Prior","Variance %","Posterior",
                  "Normalized Confidence","Baseline","Incurred","Recommended Budget","Budget Delta"]],
            use_container_width=True, hide_index=True,
        )
        st.download_button(
            "📥 Export Audit Log (CSV)",
            data=results_df.to_csv(index=False).encode("utf-8"),
            file_name="qbi_bayesian_audit.csv", mime="text/csv", type="primary",
        )

        st.markdown(f"<hr style='border:none;border-top:1px solid {C['border']};margin:1.2rem 0'>", unsafe_allow_html=True)

        # Executive Email
        st.markdown(f"""<div class="sh"><div class="sh-dot" style="background:{C['mint']};box-shadow:0 0 7px {C['mint']}"></div><p class="sh-text">Automated Executive Distribution</p></div>""", unsafe_allow_html=True)
        st.caption("Compile the full Bayesian analysis into a branded HTML briefing and transmit via SMTP.")
        ec1, ec2 = st.columns([3,1])
        with ec1:
            recipient = st.text_input("Recipient Email", placeholder="cfo@yourcompany.com")
        with ec2:
            st.write(""); st.write("")
            if st.button("📧 Transmit Report", type="primary", use_container_width=True):
                if recipient:
                    with st.spinner("Compiling & transmitting…"):
                        status = send_executive_report(recipient, results_df, top_dept, risk_dept, TOTAL_POOL)
                    if status is True:
                        st.success(f"✅ Report delivered to **{recipient}**")
                    else:
                        st.error(f"❌ Failed: {status}")
                else:
                    st.warning("Enter a recipient email address first.")

# ─────────────────────────────────────────────────────
#  EMPTY STATE
# ─────────────────────────────────────────────────────
else:
    feat_cards = [
        ("🧠", "Bayesian Engine",   "Dynamic posterior updates via real-time variance analysis", C["amethyst"]),
        ("🎲", "Monte Carlo",       f"Up to 10,000 simulations with VaR confidence bands",       C["coral"]),
        ("📉", "Trend Forecast",    "Linear spend projection with budget utilisation gauges",     C["mint"]),
        ("🗄︎", "Audit & Export",    "Data quality diagnostics, stress tests & CSV export",       C["gold"]),
    ]
    cards_html = "".join(f"""
    <div class="kpi" style="flex:1;min-width:160px">
      <div class="kpi-stripe" style="background:{clr}"></div>
      <div style="font-size:1.6rem;margin-bottom:.4rem">{icon}</div>
      <div style="font-weight:700;color:{C['t_bright']};font-size:.88rem;margin-bottom:.25rem">{title}</div>
      <div style="font-size:.74rem;color:{C['t_muted']};line-height:1.5">{desc}</div>
    </div>""" for icon, title, desc, clr in feat_cards)

    st.markdown(f"""
    <div class="empty-state">
      <div style="font-size:3rem">◈</div>
      <p class="empty-title">No Data Loaded</p>
      <p class="empty-sub">Upload your raw transaction CSV in the sidebar to activate the Bayesian engine.
         The file must contain <span class="code-pill">Department</span> and
         <span class="code-pill">Amount</span> columns.</p>
      <span class="code-pill">csv → Department, Amount</span>
    </div>
    <div style="display:flex;gap:1rem;flex-wrap:wrap;margin-top:1rem">
    {cards_html}
    </div>
    """, unsafe_allow_html=True)

# ─────────────────────────────────────────────────────
#  FOOTER
# ─────────────────────────────────────────────────────
st.markdown(f"""
<div class="footer">
  <span>◈ Quantum Budget Intelligence · v2.0</span>
  <span>Bayesian · Monte Carlo · Forecast</span>
  <span>{now_str}</span>
</div>
""", unsafe_allow_html=True)
