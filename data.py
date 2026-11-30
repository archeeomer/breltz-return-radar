
import numpy as np
import pandas as pd

SKUS = {
    "Commuter 28L": {"price": 2499, "colours": ["Black", "Navy", "Sage Green", "Dusty Rose"], "mult": 1.0},
    "Voyager 40L": {"price": 3299, "colours": ["Black", "Olive"], "mult": 1.25},
    "Everyday Daypack": {"price": 1799, "colours": ["Black", "Grey", "Navy"], "mult": 0.8},
    "Kids School Bag": {"price": 1499, "colours": ["Blue", "Red"], "mult": 0.15},
}
COLOUR_MULT = {"Sage Green": 1.35, "Dusty Rose": 1.45}

CREATIVES = {
    "Riya - What's in my bag (UGC)": {"reported_roas": 5.0, "mult": 1.55, "flag": "Petite creator, 13-inch laptop, size not stated"},
    "Agency carousel - Fits 16-inch": {"reported_roas": 4.5, "mult": 1.45, "flag": "Claim says 16-inch, spec is 15.6-inch"},
    "Ananya - Dusty Rose reel (UGC)": {"reported_roas": 4.2, "mult": 1.5, "flag": "Golden-hour filter, colour looks warmer than product"},
    "Studio static - catalogue": {"reported_roas": 2.6, "mult": 0.8, "flag": "No conflict found"},
    "Other UGC videos": {"reported_roas": 3.0, "mult": 1.0, "flag": "Not reviewed"},
    "No ad touch (direct/search/WhatsApp)": {"reported_roas": np.nan, "mult": 0.85, "flag": "-"},
}

ASSUMPTIONS = {
    "forward_ship": 80,
    "reverse_pickup": 160,
    "qc_repack": 60,
    "seconds_share": 0.12,
    "seconds_discount": 0.40,
    "rto_cost": 240,
}


def build_orders(n=9000, seed=7):
    rng = np.random.default_rng(seed)
    ch = rng.choice(["Website", "Amazon", "Myntra"], n, p=[0.60, 0.27, 0.13])
    sku = rng.choice(list(SKUS), n, p=[0.40, 0.17, 0.25, 0.18])
    df = pd.DataFrame({"order_id": [f"BLZ{100000+i}" for i in range(n)], "channel": ch, "sku": sku})
    df["colour"] = [rng.choice(SKUS[s]["colours"], p=None) for s in df.sku]
    comm = (df.sku == "Commuter 28L") & df.colour.isin(["Sage Green", "Dusty Rose"])
    df.loc[comm, "colour"] = df.loc[comm, "colour"]
    df["price"] = df.sku.map(lambda s: SKUS[s]["price"])
    df["customer_type"] = np.where(rng.random(n) < np.where(df.sku == "Kids School Bag", 0.8, 0.22), "Repeat", "New")
    df["payment"] = np.where((df.channel == "Website") & (rng.random(n) < 0.35), "COD", "Prepaid")

    names = list(CREATIVES)
    cr = []
    for i in range(n):
        if df.channel[i] != "Website":
            cr.append("n/a")
        elif df.customer_type[i] == "Repeat" or df.sku[i] == "Kids School Bag":
            cr.append(names[5])
        else:
            p = np.array([0.20, 0.14, 0.07, 0.17, 0.22, 0.20])
            if df.sku[i] != "Commuter 28L":
                p = np.array([0.04, 0.02, 0.0, 0.20, 0.34, 0.40])
            if df.colour[i] != "Dusty Rose":
                p[2] = 0.0
            else:
                p[2] = 0.30
            p = p / p.sum()
            cr.append(rng.choice(names, p=p))
    df["creative"] = cr
    df["discount_code"] = np.where(df.creative.str.startswith("Riya"), "RIYA15",
                           np.where(df.creative.str.startswith("Ananya"), "ANANYA15", ""))

    rto = (df.payment == "COD") & (rng.random(n) < 0.175)
    df["status"] = np.where(rto, "RTO", "Delivered")

    base = df.channel.map({"Website": 0.215, "Amazon": 0.135, "Myntra": 0.31}).values
    m = df.sku.map(lambda s: SKUS[s]["mult"]).values * df.colour.map(lambda c: COLOUR_MULT.get(c, 1.0)).values
    m = m * df.creative.map(lambda c: CREATIVES[c]["mult"] if c in CREATIVES else 1.0).values
    m = m * np.where(df.customer_type == "Repeat", 0.6, 1.0)
    p = base * m
    deliv = df.status == "Delivered"
    for c in ["Website", "Amazon", "Myntra"]:
        k = (df.channel == c) & deliv
        p[k.values] = p[k.values] * (base[k.values].mean() / p[k.values].mean())
    p = np.clip(p, 0, 0.85)
    ret = deliv.values & (rng.random(n) < p)
    df["status"] = np.where(ret, "Returned", df.status)

    r = rng.random(n)
    dd = np.where(r < 0.56, "Didn't like the product", np.where(r < 0.70, "Size issue",
         np.where(r < 0.76, "Received damaged", np.where(r < 0.80, "Wrong item received", "Other"))))
    df["dropdown_reason"] = np.where(ret, dd, "")

    cause = []
    for i in range(n):
        if not ret[i]:
            cause.append("")
            continue
        s, c, cre = df.sku[i], df.colour[i], df.creative[i]
        w = {"Smaller than expected": 0.20, "Laptop does not fit as shown": 0.12, "Colour differs from photos": 0.08,
             "Changed mind / bracketing": 0.30, "Quality / damage": 0.06, "Other": 0.24}
        if s == "Commuter 28L":
            w["Smaller than expected"] += 0.10
            w["Laptop does not fit as shown"] += 0.12
        if c in COLOUR_MULT:
            w["Colour differs from photos"] += 0.35
        if cre.startswith("Riya") or cre.startswith("Agency"):
            w["Laptop does not fit as shown"] += 0.20
            w["Smaller than expected"] += 0.10
        if cre.startswith("Ananya"):
            w["Colour differs from photos"] += 0.25
        if df.channel[i] == "Myntra":
            w["Smaller than expected"] += 0.10
            w["Laptop does not fit as shown"] += 0.05
        k = list(w)
        pr = np.array([w[x] for x in k]); pr = pr / pr.sum()
        cause.append(rng.choice(k, p=pr))
    df["likely_cause"] = cause
    df["has_ticket"] = ret & (rng.random(n) < 0.35)

    A = ASSUMPTIONS
    handling = A["reverse_pickup"] + A["qc_repack"] + A["forward_ship"]
    markdown = A["seconds_share"] * A["seconds_discount"] * df.price
    df["return_cost"] = np.where(df.status == "Returned", handling + markdown, 0.0)
    df["rto_cost"] = np.where(df.status == "RTO", A["rto_cost"], 0.0)
    df["kept_revenue"] = np.where(df.status == "Delivered", df.price * np.where(df.discount_code != "", 0.85, 1.0), 0.0)
    df["gross_revenue"] = df.price * np.where(df.discount_code != "", 0.85, 1.0)
    return df
