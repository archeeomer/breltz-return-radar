
import numpy as np
import pandas as pd
import streamlit as st

import viz
from data import (AD_NAMES, CAUSES, CREATIVES, DEFAULT_COSTS, MONTHS, add_costs, build_orders)

st.set_page_config(page_title="Breltz Return Radar", page_icon="📦", layout="wide")

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
html, body, [class*="css"], .stApp { font-family: 'Inter', sans-serif; }
.stApp { background: linear-gradient(135deg, #12155a 0%, #232a9c 52%, #4a50ee 100%); background-attachment: fixed; color: #eef0ff; }
#MainMenu, footer, .stDeployButton, [data-testid="stToolbar"] { visibility: hidden; height: 0; }
header[data-testid="stHeader"] { background: transparent; }
.block-container { padding: 1.2rem 2rem 2rem 2rem; max-width: 1500px; }
section[data-testid="stSidebar"] { background: linear-gradient(180deg, #0c0f45 0%, #151a72 100%); border-right: 1px solid rgba(255,255,255,0.08); }
section[data-testid="stSidebar"] * { color: #dfe3ff; }
h1, h2, h3, h4 { color: #ffffff; letter-spacing: -0.01em; }

.topbar { display:flex; align-items:center; justify-content:space-between; background: rgba(12,15,69,0.75); border:1px solid rgba(255,255,255,0.1);
  border-radius: 12px; padding: 12px 20px; margin-bottom: 14px; backdrop-filter: blur(6px); }
.brand { font-size: 20px; font-weight: 800; color:#fff; } .brand span { color:#34e0a1; }
.sub { color:#a9b0e8; font-size: 12.5px; margin-top:2px; }
.pill { background: rgba(52,224,161,0.14); color:#34e0a1; border:1px solid rgba(52,224,161,0.4); border-radius:999px; padding:4px 12px; font-size:11.5px; font-weight:600; }

div[role="radiogroup"] { gap: 8px; flex-wrap: wrap; }
div[role="radiogroup"] label { background: rgba(12,15,69,0.65); border:1px solid rgba(255,255,255,0.12); border-radius: 999px; padding: 6px 18px; cursor:pointer; transition: all .15s; }
div[role="radiogroup"] label:hover { border-color:#34e0a1; transform: translateY(-1px); }
div[role="radiogroup"] label > div:first-child { display:none; }
div[role="radiogroup"] label:has(input:checked) { background: linear-gradient(90deg,#34e0a1,#2bb8c8); border-color: transparent; }
div[role="radiogroup"] label:has(input:checked) p { color:#06124a !important; font-weight:700; }
div[role="radiogroup"] p { font-size: 13.5px; font-weight: 600; }

.kpi { background: rgba(12,15,69,0.72); border:1px solid rgba(255,255,255,0.1); border-radius: 12px; padding: 16px 18px; height: 128px; position:relative; overflow:hidden; box-shadow: 0 6px 20px rgba(5,8,50,0.35); transition: transform .15s; }
.kpi:hover { transform: translateY(-3px); border-color: rgba(52,224,161,0.5); }
.kpi:before { content:""; position:absolute; left:0; top:0; bottom:0; width:4px; background: var(--c); }
.kpi .l { color:#a9b0e8; font-size:12px; font-weight:600; text-transform:uppercase; letter-spacing:.06em; }
.kpi .v { color:#fff; font-size:32px; font-weight:800; margin-top:6px; line-height:1.1; }
.kpi .d { display:inline-block; margin-top:8px; font-size:12px; font-weight:700; padding:2px 9px; border-radius:999px; background: var(--bg); color: var(--c); }

div[data-testid="stPlotlyChart"] { background: rgba(12,15,69,0.72); border:1px solid rgba(255,255,255,0.1); border-radius: 12px; padding: 6px; box-shadow: 0 6px 20px rgba(5,8,50,0.35); }
div[data-testid="stDataFrame"] { border:1px solid rgba(255,255,255,0.1); border-radius: 12px; overflow:hidden; }

.panel { background: rgba(12,15,69,0.72); border:1px solid rgba(255,255,255,0.1); border-radius:12px; padding:16px 18px; box-shadow: 0 6px 20px rgba(5,8,50,0.35); }
.panel h4 { margin:0 0 12px 0; font-size:14px; color:#fff; }
.bar { margin-bottom: 13px; } .bar .t { display:flex; justify-content:space-between; font-size:12.5px; color:#dfe3ff; margin-bottom:5px; }
.bar .tr { background: rgba(255,255,255,0.1); border-radius: 6px; height: 10px; } .bar .f { height:10px; border-radius:6px; background: linear-gradient(90deg,#34e0a1,#2bb8c8); }

.ccard { background: rgba(12,15,69,0.72); border:1px solid rgba(255,255,255,0.1); border-radius:12px; padding:14px 16px; height:150px; }
.ccard.sel { border-color:#34e0a1; box-shadow: 0 0 0 1px #34e0a1, 0 8px 24px rgba(52,224,161,0.18); }
.ccard .n { font-size:13px; font-weight:700; color:#fff; min-height:34px; }
.ccard .r { margin-top:8px; font-size:13px; color:#a9b0e8; } .ccard .r b { color:#fff; font-size:20px; }
.chip { display:inline-block; font-size:11px; font-weight:700; padding:2px 9px; border-radius:999px; margin-top:8px; }
.chip.bad { background: rgba(255,107,139,0.16); color:#ff6b8b; } .chip.ok { background: rgba(52,224,161,0.16); color:#34e0a1; } .chip.warn { background: rgba(255,181,71,0.16); color:#ffb547; }

.wa { background:#0f1860; border:1px solid rgba(255,255,255,0.12); border-radius: 12px; padding: 14px; }
.bubble { background:#1d6b55; color:#fff; border-radius: 12px 12px 12px 2px; padding:10px 14px; font-size:13.5px; max-width: 420px; line-height:1.45; }
.step { display:flex; gap:10px; align-items:flex-start; margin-bottom:12px; font-size:13px; color:#dfe3ff; }
.step .n { background:#34e0a1; color:#06124a; font-weight:800; border-radius:50%; min-width:24px; height:24px; display:flex; align-items:center; justify-content:center; font-size:12px; }
.foot { color:#8a92d8; font-size:11.5px; margin-top: 18px; text-align:center; }
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)


@st.cache_data
def load():
    return build_orders()


def kpi(label, value, delta, tone="green"):
    c = {"green": "#34e0a1", "amber": "#ffb547", "red": "#ff6b8b", "blue": "#7c8cff"}[tone]
    bg = {"green": "rgba(52,224,161,0.15)", "amber": "rgba(255,181,71,0.15)", "red": "rgba(255,107,139,0.15)", "blue": "rgba(124,140,255,0.18)"}[tone]
    return (f'<div class="kpi" style="--c:{c};--bg:{bg}"><div class="l">{label}</div><div class="v">{value}</div>'
            f'<div class="d">{delta}</div></div>')


def bars_html(series, title):
    rows = "".join(
        f'<div class="bar"><div class="t"><span>{k}</span><span><b>{v*100:.0f}%</b></span></div>'
        f'<div class="tr"><div class="f" style="width:{min(v*100/ max(series.max(),0.01) * 0.9, 100):.0f}%"></div></div></div>'
        for k, v in series.items())
    return f'<div class="panel"><h4>{title}</h4>{rows}</div>'


# ---------------------------------------------------------------- sidebar filters
raw = load()
with st.sidebar:
    st.markdown('<div class="brand">📦 Return <span>Radar</span></div><div class="sub">Breltz Bags</div>', unsafe_allow_html=True)
    st.markdown("&nbsp;")
    st.markdown("**Filters**")
    f_ch = st.multiselect("Channel", ["Website", "Amazon", "Myntra"], default=["Website", "Amazon", "Myntra"])
    f_sku = st.multiselect("Product", list(raw.sku.unique()), default=list(raw.sku.unique()))
    f_cust = st.radio("Customer type", ["All", "New", "Repeat"], horizontal=True)
    f_mon = st.select_slider("Months", options=MONTHS, value=(MONTHS[0], MONTHS[-1]))
    with st.expander("Cost assumptions"):
        fwd = st.number_input("Forward shipping (Rs)", 0, 300, DEFAULT_COSTS["forward"])
        rev = st.number_input("Reverse pickup (Rs)", 50, 300, DEFAULT_COSTS["reverse"])
        qc = st.number_input("QC + repack (Rs)", 0, 200, DEFAULT_COSTS["qc"])
        keep_margin = st.slider("Margin on a saved sale (%)", 10, 40, 25)

costs = dict(DEFAULT_COSTS, forward=fwd, reverse=rev, qc=qc)
df = add_costs(raw, costs)
i0, i1 = MONTHS.index(f_mon[0]), MONTHS.index(f_mon[1])
df = df[df.channel.isin(f_ch) & df.sku.isin(f_sku) & df.month.isin(MONTHS[i0:i1 + 1])]
if f_cust != "All":
    df = df[df.customer_type == f_cust]

# ---------------------------------------------------------------- header + nav
st.markdown(
    '<div class="topbar"><div><div class="brand">Return <span>Radar</span></div>'
    '<div class="sub">Why customers return, which ads are really profitable, and what to fix first</div></div>'
    '<div class="pill">Illustrative data</div></div>', unsafe_allow_html=True)
page = st.radio("Navigation", ["Overview", "Creatives", "Fix queue", "Reasons & early catch"], horizontal=True, label_visibility="collapsed")
st.markdown("&nbsp;")

if df.empty:
    st.warning("No orders match these filters. Widen the filters in the sidebar.")
    st.stop()

web = df[df.channel == "Website"]
deliv_web = web[web.status != "RTO"]
web_rate = viz.rate(deliv_web) * 100 if len(deliv_web) else np.nan

# ================================================================= OVERVIEW
if page == "Overview":
    rto = (web.status == "RTO").mean() * 100 if len(web) else np.nan
    d = df[df.status != "RTO"]
    new_r, rep_r = viz.rate(d[d.customer_type == "New"]), viz.rate(d[d.customer_type == "Repeat"])
    cost = df.return_cost.sum() + df.rto_cost.sum()
    share = cost / df.gross_revenue.sum() * 100
    k = st.columns(4)
    k[0].markdown(kpi("Website returns", f"{web_rate:.1f}%" if len(web) else "-", f"{web_rate-12:+.1f} pts vs 12% target" if len(web) else "no website orders", "red"), unsafe_allow_html=True)
    k[1].markdown(kpi("Website RTO (COD)", f"{rto:.1f}%" if len(web) else "-", "separate from returns", "amber"), unsafe_allow_html=True)
    ratio = f"{new_r/rep_r:.1f}x" if (rep_r and not np.isnan(new_r) and not np.isnan(rep_r)) else "-"
    k[2].markdown(kpi("New vs repeat buyers", ratio, "new customers return more", "blue"), unsafe_allow_html=True)
    k[3].markdown(kpi("Return + RTO cost", f"Rs {cost/1e5:.1f}L", f"{share:.1f}% of gross sales", "green"), unsafe_allow_html=True)
    st.markdown("&nbsp;")

    c1, c2, c3 = st.columns([1.05, 1.6, 1.25])
    with c1:
        if len(deliv_web):
            st.plotly_chart(viz.gauge(web_rate, 12, "Website return rate"), config={"displayModeBar": False})
    with c2:
        if len(web):
            st.plotly_chart(viz.trend(web, MONTHS[i0:i1 + 1]), config={"displayModeBar": False})
    with c3:
        st.plotly_chart(viz.channel_bar(df), config={"displayModeBar": False})
    st.markdown("&nbsp;")

    c4, c5 = st.columns([1.5, 1])
    with c4:
        st.plotly_chart(viz.heatmap(df), config={"displayModeBar": False})
    with c5:
        ret = df[df.status == "Returned"]
        if len(ret):
            st.markdown(bars_html(ret.likely_cause.value_counts(normalize=True).reindex(CAUSES).dropna().sort_values(ascending=False),
                                  "Likely cause of returns"), unsafe_allow_html=True)

# ================================================================= CREATIVES
elif page == "Creatives":
    wa = web[web.creative.isin(AD_NAMES)]
    if wa.empty:
        st.warning("Select the Website channel to see creative performance.")
        st.stop()
    g = wa.groupby("creative").agg(orders=("status", "size"), gross=("gross_revenue", "sum"), kept=("kept_revenue", "sum"),
                                   rc=("return_cost", "sum"), rt=("rto_cost", "sum")).reset_index()
    g["ret"] = g.creative.map(lambda c: viz.rate(wa[(wa.creative == c) & (wa.status != "RTO")]) * 100)
    g["reported"] = g.creative.map(lambda c: CREATIVES[c]["reported"])
    g["net"] = (g.kept - g.rc - g.rt) / (g.gross / g.reported)
    g["drop"] = (1 - g.net / g.reported) * 100
    g = g.sort_values("reported", ascending=False).reset_index(drop=True)

    pick = st.session_state.get("creative_pick", g.creative.iloc[0])
    if pick not in list(g.creative):
        pick = g.creative.iloc[0]
    cols = st.columns(len(g))
    for col, (_, r) in zip(cols, g.iterrows()):
        chip = ('<span class="chip bad">Fix claim</span>' if r["drop"] > 60 else
                '<span class="chip warn">Review</span>' if r["drop"] > 45 else '<span class="chip ok">Healthy</span>')
        sel = " sel" if r.creative == pick else ""
        col.markdown(f'<div class="ccard{sel}"><div class="n">{r.creative}</div>'
                     f'<div class="r">{r.reported:.1f}x &rarr; <b>{r.net:.1f}x</b></div>{chip}</div>', unsafe_allow_html=True)
    st.markdown("&nbsp;")
    pick = st.selectbox("Inspect a creative", list(g.creative), index=list(g.creative).index(pick), key="creative_pick")
    row = g[g.creative == pick].iloc[0]

    c1, c2 = st.columns([1.35, 1])
    with c1:
        st.plotly_chart(viz.creative_bars(g), config={"displayModeBar": False})
    with c2:
        sub = wa[(wa.creative == pick) & (wa.status == "Returned")]
        cs = sub.likely_cause.value_counts().reindex(CAUSES).dropna()
        if len(cs):
            st.plotly_chart(viz.donut(cs, f"Why {pick.split(' - ')[0]} orders come back", f"{row.ret:.0f}%"), config={"displayModeBar": False})
    k = st.columns(3)
    k[0].markdown(kpi("Reported ROAS", f"{row.reported:.1f}x", "what Meta shows", "blue"), unsafe_allow_html=True)
    k[1].markdown(kpi("Net ROAS", f"{row.net:.1f}x", f"{row['drop']:.0f}% lower after returns", "red" if row["drop"] > 60 else "green"), unsafe_allow_html=True)
    k[2].markdown(kpi("Return rate", f"{row.ret:.0f}%", f"{int(row.orders):,} orders", "amber"), unsafe_allow_html=True)
    st.markdown("&nbsp;")
    a, b = st.columns(2)
    a.markdown(f'<div class="panel"><h4>What is wrong</h4><div style="font-size:14px">{CREATIVES[pick]["issue"]}</div></div>', unsafe_allow_html=True)
    b.markdown(f'<div class="panel"><h4>What to do (keep the ad, fix the claim)</h4><div style="font-size:14px">{CREATIVES[pick]["fix"]}</div></div>', unsafe_allow_html=True)

# ================================================================= FIX QUEUE
elif page == "Fix queue":
    if web.empty:
        st.warning("Select the Website channel to model the fixes.")
        st.stop()
    fixes = pd.DataFrame({
        "Fix": ["Correct the Myntra Commuter listing (photos, litres)", "Size-comparison image and laptop-fit selector on website pages",
                "Change the '16-inch' ad copy and show laptop size in top UGC", "True-colour clip and colour note for Sage Green and Dusty Rose",
                "Exchange-first option for colour and size returns", "Fast-restock grade-A returns"],
        "Short": ["Myntra listing", "Fit selector", "Ad copy", "Colour clip", "Exchange-first", "Fast restock"],
        "Owner": ["Growth + Myntra team", "Growth + Product", "Growth + agency", "Growth + Product", "CX + Ops", "Ops"],
        "Effort": [1, 3, 1, 2, 3, 2], "Impact": [2.0, 3.0, 2.0, 1.5, 1.5, 0.0]})
    fixes["Priority"] = (fixes.Impact * 10 / fixes.Effort).round(0)
    sel = st.multiselect("Choose the fixes to roll out", list(fixes.Fix), default=list(fixes.Fix[:4]))
    cut = fixes[fixes.Fix.isin(sel)].Impact.sum()
    base = web_rate if len(deliv_web) else 22.0
    new = max(base - cut, 0)
    avoided = len(deliv_web) * cut / 100
    avg_cost = web[web.status == "Returned"].return_cost.mean() if (web.status == "Returned").any() else 0
    saved = avoided * (avg_cost + web.price.mean() * keep_margin / 100)
    cm_pts = saved / max(web.gross_revenue.sum(), 1) * 100

    k = st.columns(3)
    k[0].markdown(kpi("Projected website returns", f"{new:.1f}%", f"-{cut:.1f} pts from {base:.1f}%", "green"), unsafe_allow_html=True)
    k[1].markdown(kpi("Gap to 12% target", f"{max(new-12,0):.1f} pts", "closed" if new <= 12 else "still open", "amber"), unsafe_allow_html=True)
    k[2].markdown(kpi("Margin gained", f"+{cm_pts:.1f} pts", f"Rs {saved/1e5:.1f}L in this sample", "blue"), unsafe_allow_html=True)
    st.markdown("&nbsp;")
    c1, c2 = st.columns([1, 1.1])
    with c1:
        st.plotly_chart(viz.gauge(new, 12, "Projected website return rate"), config={"displayModeBar": False})
    with c2:
        st.plotly_chart(viz.impact_matrix(fixes, sel), config={"displayModeBar": False})
    st.dataframe(fixes.sort_values("Priority", ascending=False)[["Fix", "Owner", "Effort", "Impact", "Priority"]], hide_index=True,
                 column_config={"Effort": st.column_config.NumberColumn("Effort (1-5)"),
                                "Impact": st.column_config.NumberColumn("Impact (pts)", format="%.1f"),
                                "Priority": st.column_config.ProgressColumn("Priority", min_value=0, max_value=20, format="%d")})

# ================================================================= REASONS
else:
    ret = df[df.status == "Returned"]
    if ret.empty:
        st.warning("No returns in this selection.")
        st.stop()
    c1, c2 = st.columns(2)
    with c1:
        st.plotly_chart(viz.reason_bars(ret.dropdown_reason.value_counts(normalize=True), "Today: the return dropdown", viz.RED), config={"displayModeBar": False})
    with c2:
        st.plotly_chart(viz.reason_bars(ret.likely_cause.value_counts(normalize=True), "With Return Radar: structured, order-linked", viz.GREEN), config={"displayModeBar": False})
    st.markdown("&nbsp;")

    left, right = st.columns([1.1, 1])
    with left:
        st.markdown('<div class="panel"><h4>Return request, as the customer sees it</h4></div>', unsafe_allow_html=True)
        oid = st.text_input("Order ID", value=ret.order_id.iloc[0])
        why = st.selectbox("What went wrong?", ["Smaller than I expected", "My laptop does not fit", "Colour looks different",
                                                 "Ordered two colours", "Damaged or wrong item", "Other"])
        offer = None
        if why == "My laptop does not fit":
            lap = st.radio("Laptop size", ["13-14 inch", "15.6 inch", "16 inch"], horizontal=True)
            offer = ("This bag officially fits up to 15.6-inch. We can swap it for a larger bag, free." if lap == "16 inch"
                     else "This laptop fits the padded back compartment. Here is a 20-second video showing how.")
        elif why == "Colour looks different":
            offer = "Free exchange to another colour. Studio photos are colour-accurate; some reels use filters."
        elif why == "Ordered two colours":
            offer = "Keep one, return one. Get instant exchange credit instead of waiting for a refund."
        elif why == "Smaller than I expected":
            offer = "See the bag next to a 15.6-inch laptop, or swap it for the 40L."
        if offer:
            st.success(offer)
        if st.button("Submit return request", type="primary"):
            st.toast(f"Saved against {oid}: {why}")
    with right:
        st.markdown(
            '<div class="panel"><h4>Early catch: what happens after checkout</h4>'
            '<div class="step"><div class="n">1</div><div>Order placed. Radar flags risky combinations: a 16-inch laptop claim, a Sage or Dusty Rose bag, or two colours of one bag.</div></div>'
            '<div class="step"><div class="n">2</div><div>A WhatsApp message goes out within an hour of delivery.</div></div>'
            '<div class="wa"><div class="bubble">Hi Riya! Quick tip: your laptop slides into the padded back compartment. '
            'Need help with fit or colour? Reply 1 for a free exchange.</div></div>'
            '<div class="step" style="margin-top:12px"><div class="n">3</div><div>The reply is saved to the same order, so the reason is never lost across Shopify, Freshdesk and the returns sheet.</div></div>'
            '</div>', unsafe_allow_html=True)
    st.markdown("&nbsp;")
    bx = df[df.channel == "Website"].copy()
    bx["Customer"] = "C" + (bx.index % 700).astype(str).str.zfill(3)
    pair = bx.groupby(["Customer", "sku"]).filter(lambda x: len(x) == 2 and x.colour.nunique() == 2)
    st.markdown(f"**Two colours of the same bag: {pair.Customer.nunique()} customers flagged**")
    st.dataframe(pair.sort_values(["Customer", "order_id"]).head(12)[["Customer", "order_id", "sku", "colour", "payment", "status"]].rename(
        columns={"order_id": "Order", "sku": "Product", "colour": "Colour", "payment": "Payment", "status": "Outcome"}), hide_index=True)

st.markdown('<div class="foot">Illustrative data modelled on the Breltz Bags discovery call figures.</div>', unsafe_allow_html=True)
