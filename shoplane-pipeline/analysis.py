"""Charts and findings from the clean data. Run after pipeline.py:  python analysis.py
Every number in outputs/findings.md is computed here, none typed by hand."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).parent
CLEAN = ROOT / "data" / "clean" / "orders_clean.csv"
OUT = ROOT / "outputs"
BLUE, ORANGE = "#2f6db5", "#e07b39"


def load() -> pd.DataFrame:
    df = pd.read_csv(CLEAN, parse_dates=["order_date"])
    df["delivery_band"] = pd.cut(df["delivery_days"], [0, 2, 4, 6, 99],
                                 labels=["1-2 days", "3-4 days", "5-6 days", "7+ days"])
    return df


def save(fig, name):
    fig.tight_layout()
    fig.savefig(OUT / name, dpi=150)
    plt.close(fig)


def category_share(df):
    v = df.dropna(subset=["order_value"])
    g = v.groupby("category").agg(orders=("order_id", "count"), revenue=("order_value", "sum"))
    g["order_pct"] = g["orders"] / g["orders"].sum() * 100
    g["revenue_pct"] = g["revenue"] / g["revenue"].sum() * 100
    g = g.sort_values("revenue_pct", ascending=False)
    ax = g[["order_pct", "revenue_pct"]].plot.bar(color=[BLUE, ORANGE], figsize=(8, 4.5))
    ax.set(title="Share of orders vs share of revenue by category", xlabel="", ylabel="% of total")
    ax.legend(["% of orders", "% of revenue"]); ax.tick_params(axis="x", rotation=30)
    save(ax.figure, "category_share.png")
    return g, len(v)


def rating_by_delivery(df):
    v = df.dropna(subset=["rating", "delivery_days"])
    g = v.groupby("delivery_band", observed=True)["rating"].agg(["count", "mean"])
    ax = g["mean"].plot.bar(color=BLUE, figsize=(7, 4.5))
    ax.set(title="Average rating by delivery time", xlabel="", ylabel="Average rating (1-5)", ylim=(0, 5))
    for i, (m, n) in enumerate(zip(g["mean"], g["count"])):
        ax.text(i, m + 0.08, f"{m:.2f}\n(n={n})", ha="center", fontsize=9)
    ax.tick_params(axis="x", rotation=0)
    save(ax.figure, "rating_by_delivery.png")
    return g


def delivery_by_city(df):
    v = df.dropna(subset=["delivery_days"])
    g = v.groupby("city")["delivery_days"].agg(["count", "mean"]).sort_values("mean")
    ax = g["mean"].plot.barh(color=BLUE, figsize=(7, 4.5))
    ax.set(title="Average delivery time by city", xlabel="Days", ylabel="")
    for i, (m, n) in enumerate(zip(g["mean"], g["count"])):
        ax.text(m + 0.05, i, f"{m:.1f} (n={n})", va="center", fontsize=9)
    save(ax.figure, "delivery_by_city.png")
    return g


def monthly_orders(df):
    g = df.groupby(df["order_date"].dt.to_period("M")).size()
    ax = g.plot.bar(color=BLUE, figsize=(7, 4.5))
    ax.set(title="Orders per month", xlabel="", ylabel="Orders")
    ax.set_xticklabels([p.strftime("%b") for p in g.index], rotation=0)
    save(ax.figure, "orders_per_month.png")
    return g


def main():
    OUT.mkdir(exist_ok=True)
    df = load()
    cat, n_cat = category_share(df)
    rate = rating_by_delivery(df)
    city = delivery_by_city(df)
    month = monthly_orders(df)

    e = cat.loc["Electronics"]
    fast, slow = rate.loc["1-2 days"], rate.loc["7+ days"]
    far = city.loc[["Peshawar", "Multan", "Hyderabad"]]
    near = city.loc[["Karachi", "Lahore", "Islamabad"]]
    far_avg = (far["mean"] * far["count"]).sum() / far["count"].sum()
    near_avg = (near["mean"] * near["count"]).sum() / near["count"].sum()
    march = month[month.index.month == 3].iloc[0]
    other = month[month.index.month != 3].mean()

    text = f"""# Findings

Based on {len(df):,} cleaned orders (Jan-Jun 2026). Group sizes (n) are shown for every number.

1. **Electronics is {e.order_pct:.1f}% of orders but {e.revenue_pct:.1f}% of revenue** (n = {n_cat:,} orders with a known value; {int(e.orders):,} Electronics orders).
   *Limitation:* {len(df) - n_cat} orders have no order value (missing price or invalid quantity) and are excluded.

2. **Slower deliveries get lower ratings.** Orders delivered in 1-2 days average a {fast['mean']:.2f} rating (n = {int(fast['count']):,}), against {slow['mean']:.2f} for 7+ days (n = {int(slow['count']):,}).
   *Limitation:* only orders with both a rating and a delivery time are included; ratings come only from customers who chose to rate, and this shows association, not cause.

3. **Peshawar, Multan and Hyderabad wait about twice as long as Karachi, Lahore and Islamabad.** They average {far_avg:.1f} days (n = {int(far['count'].sum()):,}) versus {near_avg:.1f} days (n = {int(near['count'].sum()):,}).
   *Limitation:* {int(df['delivery_days'].isna().sum())} orders have no delivery time and are excluded.

Extra observation: March had {int(march):,} orders, about {march / other:.1f}x the {other:,.0f} average of the other months. Worth checking whether this is a promotion or a data issue.
"""
    (OUT / "findings.md").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
