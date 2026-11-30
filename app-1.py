
import numpy as np
import pandas as pd
import altair as alt
import streamlit as st
from data import build_orders, CREATIVES, ASSUMPTIONS

st.set_page_config(page_title="Breltz Return Radar", page_icon="📦", layout="wide")


@st.cache_data
def load():
    return build_orders()


df = load()
web = df[df.channel == "Website"]

st.title("📦 Breltz Return Radar")
st.caption(
    "Prototype for the Breltz Bags x Hawky.ai discovery call. All order-level data is ILLUSTRATIVE and generated to "
    "mirror figures quoted on the call; it is not real Breltz data. Cost inputs marked (assumed) are adjustable."
)

with st.sidebar:
    st.header("Cost assumptions (assumed)")
    fwd = st.number_input("Forward shipping per order (Rs)", 0, 300, ASSUMPTIONS["forward_ship"])
    rev = st.number_input("Reverse pickup per return (Rs)", 100, 250, ASSUMPTIONS["reverse_pickup"])
    qc = st.number_input("QC + repack per return (Rs)", 0, 200, ASSUMPTIONS["qc_repack"])
    st.caption("Call says reverse pickup is Rs 140-180; 12% of returns sell as seconds at 40% off.")
    st.divider()
    st.markdown("**Who is this for?**")
    persona = st.radio("Highlight for", ["Aditya (CEO)", "Sneha (Growth)", "Farhan (Ops)", "Pooja (CX)"])

df = df.copy()
df["return_cost"] = np.where(df.status == "Returned",
                             fwd + rev + qc + ASSUMPTIONS["seconds_share"] * ASSUMPTIONS["seconds_discount"] * df.price, 0.0)
df["rto_cost"] = np.where(df.status == "RTO", fwd + rev, 0.0)
web = df[df.channel == "Website"]

tabs = st.tabs(["1. Monday view", "2. Creative net ROAS", "3. Fix queue", "4. Reasons & early catch"])

focus = {
    "Aditya (CEO)": "Wants numbers, not gut feel, and a plan that does not kill growth. Start with tab 1, then tab 3.",
    "Sneha (Growth)": "Wants to know which ads are profitable after returns. Go to tab 2.",
    "Farhan (Ops)": "Wants fewer bags back and less stuck stock. See tab 1 (grade-A share) and tab 3 (fast restock).",
    "Pooja (CX)": "Wants to catch returns early and capture real reasons. Go to tab 4.",
}
st.info(f"**{persona}:** {focus[persona]}")

# ---------------- Tab 1
with tabs[0]:
    st.subheader("The 30% is two different problems")
    deliv_web = web[web.status != "RTO"]
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Website RTO (of all orders)", f"{(web.status=='RTO').mean():.1%}")
    c2.metric("Website customer-initiated returns", f"{(deliv_web.status=='Returned').mean():.1%}", "target < 12%", delta_color="off")
    c3.metric("Amazon returns", f"{(df[df.channel=='Amazon'].status=='Returned').mean():.1%}")
    c4.metric("Myntra returns", f"{(df[df.channel=='Myntra'].status=='Returned').mean():.1%}")

    left, right = st.columns(2)
    ch = df[df.status != "RTO"].groupby("channel").apply(lambda x: (x.status == "Returned").mean()).reset_index(name="rate")
    left.markdown("**Customer-initiated return rate by channel**")
    left.altair_chart(alt.Chart(ch).mark_bar().encode(x="channel", y=alt.Y("rate:Q", axis=alt.Axis(format="%")),
                      color=alt.value("#4C78A8")).properties(height=260), use_container_width=True)
    ct = df[(df.status != "RTO")].groupby(["customer_type"]).apply(lambda x: (x.status == "Returned").mean()).reset_index(name="rate")
    right.markdown("**New vs repeat customers** (the call has no such cut today)")
    right.altair_chart(alt.Chart(ct).mark_bar().encode(x="customer_type", y=alt.Y("rate:Q", axis=alt.Axis(format="%")),
                       color=alt.value("#F58518")).properties(height=260), use_container_width=True)

    st.markdown("**Return rate by SKU and colour (delivered orders)**")
    hm = df[df.status != "RTO"].groupby(["sku", "colour"]).apply(lambda x: (x.status == "Returned").mean()).reset_index(name="rate")
    hm["n"] = df[df.status != "RTO"].groupby(["sku", "colour"]).size().values
    st.altair_chart(alt.Chart(hm).mark_rect().encode(x="colour:N", y="sku:N",
                    color=alt.Color("rate:Q", scale=alt.Scale(scheme="reds"), legend=alt.Legend(format="%")),
                    tooltip=["sku", "colour", alt.Tooltip("rate:Q", format=".1%"), "n"]).properties(height=240), use_container_width=True)

    total_cost = df.return_cost.sum() + df.rto_cost.sum()
    st.metric("Return + RTO handling cost in this sample (Rs)", f"{total_cost:,.0f}",
              f"{total_cost / df.gross_revenue.sum():.1%} of gross sales", delta_color="off")

    with st.expander("What the call told us (evidence trail)"):
        st.markdown(
            "- **[02:32]** RTO is mostly COD: 17-18% of COD orders; COD is 35% of website orders.\n"
            "- **[02:56]** Customer-initiated returns: website 21-22%, Myntra ~31%, Amazon 13-14%.\n"
            "- **[06:56]** 75-80% of Commuter returns are grade A (unused); damage is 4-5%. So not a quality problem.\n"
            "- **[11:06]** Colour complaints on Sage Green and Dusty Rose; reels are filtered.\n"
            "- **[10:22]** Ad says 16-inch; spec says 15.6-inch.\n"
            "- **[12:41]** Myntra listing still shows the old Commuter 30 photos.\n"
            "- **[13:11]** Amazon has reviews, customer photos and a size-comparison image; the website does not.\n"
            "- **[14:44]** Nobody has joined ad data to returns."
        )

# ---------------- Tab 2
with tabs[1]:
    st.subheader("Which ads are profitable after returns?")
    st.caption("Reported ROAS inputs are set to the range quoted on the call. Net ROAS = (kept revenue - return and RTO cost) / ad spend.")
    g = web.groupby("creative").agg(orders=("order_id", "count"), gross=("gross_revenue", "sum"), kept=("kept_revenue", "sum"),
                                    rc=("return_cost", "sum"), rtoc=("rto_cost", "sum"),
                                    ret=("status", lambda s: (s == "Returned").mean())).reset_index()
    g["reported"] = g.creative.map(lambda c: CREATIVES[c]["reported_roas"])
    g = g.dropna(subset=["reported"])
    g["spend"] = g.gross / g.reported
    g["net"] = (g.kept - g.rc - g.rtoc) / g.spend
    g["gap"] = g.reported - g.net
    g["flag"] = g.creative.map(lambda c: CREATIVES[c]["flag"])
    long = g.melt(id_vars="creative", value_vars=["reported", "net"], var_name="metric", value_name="roas")
    st.altair_chart(alt.Chart(long).mark_bar().encode(y=alt.Y("creative:N", sort="-x", title=None), x="roas:Q",
                    yOffset="metric:N", color=alt.Color("metric:N", scale=alt.Scale(domain=["reported", "net"], range=["#9ecae1", "#d62728"]))
                    ).properties(height=320), use_container_width=True)
    show = g[["creative", "orders", "ret", "reported", "net", "gap", "flag"]].rename(columns={
        "creative": "Creative", "orders": "Orders", "ret": "Return rate", "reported": "Reported ROAS", "net": "Net ROAS", "gap": "Gap", "flag": "Claim / content check"})
    st.dataframe(show.style.format({"Return rate": "{:.0%}", "Reported ROAS": "{:.1f}x", "Net ROAS": "{:.1f}x", "Gap": "{:.1f}x"}),
                 use_container_width=True, hide_index=True)
    st.success("Read-out: the ads that look best on Meta lose the most once returns are counted. "
               "Recommendation: do not kill them. Fix the claim (show laptop size, state the bag size, use true-colour footage), then re-test.")
    st.markdown("**Claims register check** (product team signs off before an ad goes live)")
    st.table(pd.DataFrame({
        "Claim in ad": ["Fits up to 16-inch laptops", "Roomy office bag (creator, 13-inch laptop)", "Dusty Rose shown at sunset"],
        "Source of truth": ["Spec: 15.6-inch", "Spec: 28L, officially 15.6-inch", "Studio photo colour"],
        "Status": ["Conflict - fix copy", "Missing context - add size reference", "Colour shifted - add true-colour clip"]}))

# ---------------- Tab 3
with tabs[2]:
    st.subheader("Fix queue: what to do first")
    fixes = pd.DataFrame({
        "Fix": ["Correct Myntra Commuter listing (photos, litres)", "Size-comparison image + laptop-fit selector on website PDP",
                "Change '16-inch' ad copy and add laptop size in top UGC", "True-colour clip + colour note for Sage / Dusty Rose",
                "Exchange-first return option (colour/size)", "Fast-restock grade-A returns"],
        "Owner": ["Growth + Myntra category", "Growth + Product", "Growth + agency", "Growth + Product", "CX + Ops", "Ops"],
        "Effort (1-5)": [1, 3, 1, 2, 3, 2],
        "Est. return reduction (pts, assumed)": [2.0, 3.0, 2.0, 1.5, 1.5, 0.0],
    })
    fixes["Priority score"] = (fixes["Est. return reduction (pts, assumed)"] * 10 / fixes["Effort (1-5)"]).round(1)
    st.dataframe(fixes.sort_values("Priority score", ascending=False), use_container_width=True, hide_index=True)
    st.caption("Impact figures are planning assumptions to be validated in the pilot, not measured results.")

    st.markdown("### Savings simulator")
    selected = st.multiselect("Fixes to apply", fixes.Fix.tolist(), default=fixes.Fix.tolist()[:4])
    base_rate = (deliv_web.status == "Returned").mean() * 100
    cut = fixes[fixes.Fix.isin(selected)]["Est. return reduction (pts, assumed)"].sum()
    new_rate = max(base_rate - cut, 0)
    avoided = len(deliv_web) * (cut / 100)
    avg_cost = web[web.status == "Returned"].return_cost.mean()
    avg_price = web.price.mean()
    saved = avoided * (avg_cost + 0.0)
    kept_gain = avoided * avg_price * 0.5
    a, b, c = st.columns(3)
    a.metric("Website return rate", f"{new_rate:.1f}%", f"{-cut:.1f} pts vs {base_rate:.1f}%", delta_color="inverse")
    b.metric("Handling cost avoided (sample, Rs)", f"{saved:,.0f}")
    c.metric("Distance to 12% target", f"{max(new_rate - 12, 0):.1f} pts")
    st.caption("Only the targets of 12% website returns and 18% contribution margin come from the call; the rest is for discussion.")

# ---------------- Tab 4
with tabs[3]:
    st.subheader("Why people return: dropdown vs what tickets say")
    ret = df[df.status == "Returned"]
    l, r = st.columns(2)
    d = ret.dropdown_reason.value_counts(normalize=True).reset_index()
    d.columns = ["reason", "share"]
    l.markdown("**Today: dropdown (useless)**")
    l.altair_chart(alt.Chart(d).mark_bar().encode(y=alt.Y("reason:N", sort="-x", title=None), x=alt.X("share:Q", axis=alt.Axis(format="%"))).properties(height=240), use_container_width=True)
    t = ret[ret.has_ticket].likely_cause.value_counts(normalize=True).reset_index()
    t.columns = ["cause", "share"]
    r.markdown("**Proposed: structured reason linked to the order (tickets, illustrative)**")
    r.altair_chart(alt.Chart(t).mark_bar(color="#2ca02c").encode(y=alt.Y("cause:N", sort="-x", title=None), x=alt.X("share:Q", axis=alt.Axis(format="%"))).properties(height=240), use_container_width=True)

    st.markdown("### Mock: return request flow")
    with st.container(border=True):
        oid = st.text_input("Order ID", value=ret.order_id.iloc[0])
        why = st.selectbox("What was the main issue?", ["Smaller than I expected", "My laptop does not fit", "Colour looks different", "Changed my mind / ordered two colours", "Damaged or wrong item", "Other"])
        if why == "My laptop does not fit":
            lap = st.selectbox("Laptop size", ["13-14 inch", "15.6 inch", "16 inch"])
            if lap == "16 inch":
                st.warning("This bag officially fits up to 15.6-inch. We can exchange it for a bigger bag, free.")
            else:
                st.info("This laptop should fit the padded back compartment. Tip: use the rear sleeve (see 20-sec video). Still want to return?")
        elif why == "Colour looks different":
            st.info("Offer: free exchange to another colour. Studio photos are colour-accurate; some reels use filters.")
        elif why == "Changed my mind / ordered two colours":
            st.info("Offer: keep one, return one. Show instant exchange credit instead of refund.")
        st.button("Submit (demo only)")

    st.markdown("### Early-catch flag: same SKU, two colours, same customer")
    bx = df[df.channel == "Website"].copy()
    bx["customer"] = (bx.index % 700).astype(str)
    dup = bx.groupby(["customer", "sku"]).filter(lambda x: x.colour.nunique() > 1 and len(x) == 2).head(8)
    st.dataframe(dup[["customer", "order_id", "sku", "colour", "payment"]], use_container_width=True, hide_index=True)
    st.caption("Customer IDs here are synthetic. In the pilot, match on phone/email in Shopify. Trigger a WhatsApp nudge about exchange or fit.")
    st.code("Hi! Thanks for your order. Quick tip: your laptop goes in the padded back compartment. "
            "Need help with fit or colour? Reply 1 for a free exchange.", language=None)
