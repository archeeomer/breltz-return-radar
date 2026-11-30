
import numpy as np
import pandas as pd
import plotly.graph_objects as go

GREEN, BLUE, AMBER, RED, LILAC = "#34e0a1", "#7c8cff", "#ffb547", "#ff6b8b", "#b8a6ff"
TEXT, MUTED, GRID = "#eef0ff", "#a9b0e8", "rgba(255,255,255,0.08)"
FONT = "Inter, Segoe UI, sans-serif"


def _base(fig, title=None, height=300, margin=None):
    fig.update_layout(
        title=dict(text=title, x=0.02, y=0.96, font=dict(size=14, color=TEXT)) if title else None,
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", height=height,
        font=dict(family=FONT, color=MUTED, size=12), margin=margin or dict(l=16, r=16, t=48 if title else 16, b=16),
        hoverlabel=dict(bgcolor="#1c2070", font_color="white", bordercolor=GREEN),
        legend=dict(orientation="h", y=-0.18, x=0, font=dict(color=MUTED)),
    )
    fig.update_xaxes(gridcolor=GRID, zeroline=False, linecolor=GRID)
    fig.update_yaxes(gridcolor=GRID, zeroline=False, linecolor=GRID)
    return fig


def rate(x):
    return (x.status == "Returned").mean() if len(x) else np.nan


def gauge(value, target, title):
    top = max(40, value * 1.4)
    fig = go.Figure(go.Indicator(
        mode="gauge+number", value=value,
        number=dict(suffix="%", font=dict(size=40, color=TEXT)),
        gauge=dict(axis=dict(range=[0, top], tickcolor=MUTED, tickfont=dict(color=MUTED, size=10)),
                   bar=dict(color=GREEN if value <= target else AMBER, thickness=0.28),
                   bgcolor="rgba(255,255,255,0.06)", borderwidth=0,
                   steps=[dict(range=[0, target], color="rgba(52,224,161,0.22)")],
                   threshold=dict(line=dict(color="white", width=3), thickness=0.85, value=target)),
    ))
    _base(fig, title, 290, dict(l=24, r=24, t=70, b=10))
    fig.add_annotation(x=0.5, y=0.0, text=f"Target {target:.0f}%", showarrow=False, font=dict(color=MUTED, size=12), yshift=-6)
    return fig


def trend(web, months):
    d = web[web.status != "RTO"]
    allr = d.groupby("month").apply(rate, include_groups=False).reindex(months) * 100
    ad = d[(d.sku == "Commuter 28L") & (d.creative != "No ad touch")]
    adr = ad.groupby("month").apply(rate, include_groups=False).reindex(months) * 100
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=months, y=allr, name="Website overall", mode="lines+markers", line=dict(color=BLUE, width=3, shape="spline"),
                             fill="tozeroy", fillcolor="rgba(124,140,255,0.18)", hovertemplate="%{x}: %{y:.1f}%<extra>Website overall</extra>"))
    fig.add_trace(go.Scatter(x=months, y=adr, name="Commuter 28L from ads", mode="lines+markers", line=dict(color=GREEN, width=3, shape="spline"),
                             hovertemplate="%{x}: %{y:.1f}%<extra>Commuter 28L from ads</extra>"))
    fig.add_hline(y=12, line=dict(color=AMBER, dash="dash", width=1.5), annotation_text="12% target", annotation_font_color=AMBER)
    _base(fig, "Website return rate by month", 290)
    fig.update_yaxes(ticksuffix="%", rangemode="tozero")
    return fig


def channel_bar(df):
    d = df[df.status != "RTO"].groupby("channel").apply(rate, include_groups=False).mul(100).reindex(["Website", "Myntra", "Amazon"]).dropna()
    fig = go.Figure(go.Bar(x=d.index, y=d.values, marker=dict(color=[BLUE, RED, GREEN][:len(d)], cornerradius=6),
                           text=[f"{v:.1f}%" for v in d.values], textposition="outside", textfont=dict(color=TEXT),
                           hovertemplate="%{x}: %{y:.1f}% of delivered orders returned<extra></extra>"))
    fig.add_hline(y=12, line=dict(color=AMBER, dash="dash", width=1.5))
    _base(fig, "Customer-initiated returns by channel", 290)
    fig.update_yaxes(ticksuffix="%", range=[0, max(40, d.max() * 1.25)])
    return fig


def heatmap(df):
    d = df[df.status != "RTO"]
    g = d.groupby(["sku", "colour"]).agg(rate=("status", lambda s: (s == "Returned").mean() * 100), n=("status", "size")).reset_index()
    skus = list(dict.fromkeys(g.sku)); cols = list(dict.fromkeys(g.colour))
    z = np.full((len(skus), len(cols)), np.nan); nn = np.zeros_like(z)
    for _, r in g.iterrows():
        z[skus.index(r.sku), cols.index(r.colour)] = r.rate; nn[skus.index(r.sku), cols.index(r.colour)] = r.n
    txt = [[("" if np.isnan(v) else f"{v:.0f}%") for v in row] for row in z]
    fig = go.Figure(go.Heatmap(z=z, x=cols, y=skus, text=txt, texttemplate="%{text}", customdata=nn,
                               colorscale=[[0, "#2b2fa8"], [0.5, "#7c5cff"], [1, "#ff6b8b"]], showscale=False, xgap=3, ygap=3,
                               hovertemplate="%{y} / %{x}<br>%{z:.1f}% returned<br>%{customdata:.0f} orders<extra></extra>"))
    _base(fig, "Return rate by product and colour", 330)
    fig.update_yaxes(autorange="reversed")
    return fig


def creative_bars(g):
    g = g.sort_values("reported")
    fig = go.Figure()
    fig.add_trace(go.Bar(y=g.creative, x=g.reported, name="Reported ROAS", orientation="h", marker=dict(color="rgba(124,140,255,0.55)", cornerradius=4),
                         text=[f"{v:.1f}x" for v in g.reported], textposition="outside", textfont=dict(color=MUTED)))
    fig.add_trace(go.Bar(y=g.creative, x=g.net, name="Net ROAS after returns", orientation="h", marker=dict(color=GREEN, cornerradius=4),
                         text=[f"{v:.1f}x" for v in g.net], textposition="outside", textfont=dict(color=TEXT)))
    fig.update_layout(barmode="group", bargap=0.35)
    _base(fig, "Reported vs net ROAS by creative", 380, dict(l=10, r=40, t=48, b=10))
    fig.update_xaxes(ticksuffix="x", range=[0, max(6, g.reported.max() * 1.15)])
    return fig


def donut(series, title, center=None):
    colors = [BLUE, GREEN, AMBER, RED, LILAC, "#5bc0ff"]
    fig = go.Figure(go.Pie(labels=series.index, values=series.values, hole=0.66, sort=False,
                           marker=dict(colors=colors, line=dict(color="#1a1e6e", width=2)), textinfo="none",
                           hovertemplate="%{label}: %{percent}<extra></extra>"))
    _base(fig, title, 330)
    fig.update_layout(legend=dict(orientation="h", y=-0.05, font=dict(size=11, color=MUTED)))
    if center:
        fig.add_annotation(text=center, x=0.5, y=0.5, showarrow=False, font=dict(size=26, color=TEXT))
    return fig


def reason_bars(series, title, color):
    s = series.sort_values()
    fig = go.Figure(go.Bar(y=s.index, x=s.values * 100, orientation="h", marker=dict(color=color, cornerradius=4),
                           text=[f"{v*100:.0f}%" for v in s.values], textposition="outside", textfont=dict(color=TEXT),
                           hovertemplate="%{y}: %{x:.1f}%<extra></extra>"))
    _base(fig, title, 320, dict(l=10, r=40, t=48, b=10))
    fig.update_xaxes(ticksuffix="%", range=[0, max(s.values * 100) * 1.25])
    return fig


def impact_matrix(fixes, selected):
    fig = go.Figure()
    for sel, color in [(False, "rgba(169,176,232,0.55)"), (True, GREEN)]:
        d = fixes[fixes.Fix.isin(selected) == sel]
        fig.add_trace(go.Scatter(x=d.Effort, y=d.Impact, mode="markers+text", name="Selected" if sel else "Not selected",
                                 text=d.Short, textposition="top center", textfont=dict(color=TEXT, size=11),
                                 marker=dict(size=d.Impact * 14 + 14, color=color, line=dict(color="white", width=1)),
                                 customdata=d.Fix, hovertemplate="%{customdata}<br>Effort %{x}/5, impact %{y} pts<extra></extra>"))
    _base(fig, "Impact vs effort (bubble = impact)", 380)
    fig.update_xaxes(title="Effort (1 = easy)", range=[0.4, 5.2], dtick=1)
    fig.update_yaxes(title="Return-rate reduction (pts)", range=[-0.3, 4.2])
    return fig
