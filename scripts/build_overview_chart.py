"""Build a 2x2 overview chart from the Automotive repo's synthetic data generator.

Usage: python scripts/build_overview_chart.py  (needs matplotlib)
"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mt
import pandas as pd

repo = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1]
out = Path(sys.argv[2]) if len(sys.argv) > 2 else repo / "docs/images/operations-overview.png"
sys.path.insert(0, str(repo / "src"))
from automotive_analytics.data_generator import generate_datasets  # noqa: E402

d = generate_datasets()
sales, inv, orders = d["sales"], d["inventory"], d["service_orders"]
dealers = d["dealerships"].set_index("dealership_id")

INK, MUTED, GRID = "#1f2937", "#6b7280", "#e5e7eb"
BLUE, BLUE_L, ORANGE = "#2563eb", "#93c5fd", "#ea580c"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "text.color": INK,
                     "axes.labelcolor": MUTED, "xtick.color": MUTED, "ytick.color": MUTED,
                     "axes.edgecolor": GRID})

fig, ax = plt.subplots(2, 2, figsize=(14, 8), dpi=110)
fig.patch.set_facecolor("white")


def style(a, title):
    a.set_title(title, loc="left", fontsize=12, fontweight="bold", color=INK, pad=10)
    for s in ("top", "right"):
        a.spines[s].set_visible(False)
    a.grid(axis="y", color=GRID, linewidth=0.8)
    a.set_axisbelow(True)


money = mt.FuncFormatter(lambda v, _: f"${v/1e6:.1f}M")

# 1. Revenue and gross margin by body type
v = d["vehicles"].set_index("vehicle_id")
bt = sales.assign(body=sales.vehicle_id.map(v.body_type)).groupby("body")[["sale_price", "gross_profit"]].sum()
bt = bt.sort_values("sale_price", ascending=False)
ax[0, 0].bar(bt.index, bt.sale_price.values, color=BLUE)
ax[0, 0].yaxis.set_major_formatter(money)
style(ax[0, 0], "Vehicle sales revenue by body type")

# 2. Gross profit by dealership
gp = sales.groupby("dealership_id").gross_profit.sum().sort_values()
labels = [dealers.loc[i, "dealership_name"].rsplit(" ", 1)[0] for i in gp.index]
ax[0, 1].barh(labels, gp.values, color=BLUE)
ax[0, 1].xaxis.set_major_formatter(money)
ax[0, 1].grid(axis="x", color=GRID, linewidth=0.8)
ax[0, 1].grid(axis="y", visible=False)
style(ax[0, 1], "Gross profit by dealership")
ax[0, 1].grid(axis="y", visible=False)
ax[0, 1].grid(axis="x", color=GRID, linewidth=0.8)

# 3. Inventory aging, equal 30-day buckets
edges = list(range(0, 241, 30))
names = [f"{lo+1 if lo else 0}-{lo+30}" for lo in edges[:-1]]
aging = pd.cut(inv.days_in_inventory, bins=[-1] + edges[1:], labels=names).value_counts().reindex(names)
colors = [BLUE_L if lo < 90 else ORANGE for lo in edges[:-1]]
ax[1, 0].bar(names, aging.values, color=colors)
ax[1, 0].set_xlabel("Days in inventory")
ax[1, 0].set_ylabel("Vehicles")
style(ax[1, 0], "Inventory aging (orange = slow-moving, over 90 days)")

# 4. Service revenue mix by payer type
o = orders.assign(y=pd.to_datetime(orders.opened_at).dt.year)
o = o[o.y <= 2025]  # full calendar years only
mix = o.groupby(["y", "payer_type"]).service_revenue.sum().unstack(fill_value=0)
mix.index = mix.index.astype(str)
palette = [BLUE, BLUE_L, ORANGE, "#9ca3af"]
bottom = None
for i, col in enumerate(mix.columns):
    ax[1, 1].bar(mix.index, mix[col].values, bottom=bottom, color=palette[i % 4], label=col)
    bottom = mix[col].values if bottom is None else bottom + mix[col].values
ax[1, 1].yaxis.set_major_formatter(money)
ax[1, 1].legend(frameon=False, ncol=len(mix.columns), loc="upper left", fontsize=9)
style(ax[1, 1], "Annual service revenue by payer type (2022-2025)")

fig.suptitle("Automotive Sales & Service Operations: Overview", x=0.01, ha="left",
             fontsize=16, fontweight="bold", color=INK)
fig.text(0.01, 0.005, f"Synthetic data from scripts/generate_data.py  |  {len(sales):,} sales, "
         f"{len(inv):,} inventory units, {len(orders):,} service orders, {len(dealers)} dealerships",
         fontsize=9, color=MUTED)
fig.tight_layout(rect=(0, 0.02, 1, 0.96))
out.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(out, facecolor="white")
print("saved", out)
