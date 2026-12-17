"""Render a static dashboard preview from reference output, not Power BI."""
import argparse
from pathlib import Path
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

p = argparse.ArgumentParser()
p.add_argument("--data", default="output/reference")
p.add_argument("--out", default="powerbi/preview.png")
args = p.parse_args()
data = Path(args.data)
fact = pd.read_csv(data / "fact_transactions.csv", parse_dates=["date_key"])
daily = pd.read_csv(data / "daily_kpis.csv", parse_dates=["date_key"])
posted = fact[fact.status == "POSTED"]
declines = (fact.status == "DECLINED").mean()
debit = posted.loc[posted.direction == "DEBIT", "amount_cents"].sum() / 100
credit = posted.loc[posted.direction == "CREDIT", "amount_cents"].sum() / 100
bg, ink, muted, aqua, blue = "#f3f5f8", "#10273c", "#63788a", "#008b85", "#3267c8"
plt.rcParams.update({"font.family":"DejaVu Sans","font.size":11,"axes.labelcolor":muted,
                     "xtick.color":muted,"ytick.color":muted,"axes.titleweight":"bold"})
fig = plt.figure(figsize=(14,8), facecolor=bg)
fig.text(.055,.93,"Banking transaction overview",fontsize=25,weight="bold",color=ink)
fig.text(.055,.885,"Synthetic CHF dataset  •  01 Jan – 31 Mar 2025  •  Reference output",fontsize=12,color=muted)
for i,(label,value) in enumerate([("Transactions",f"{len(fact):,}"),
                                ("Posted debit",f"CHF {debit/1e6:,.1f}m"),
                                ("Posted credit",f"CHF {credit/1e6:,.1f}m"),
                                ("Decline rate",f"{declines:.1%}")]):
    ax=fig.add_axes([.055+i*.229,.708,.21,.13]); ax.set_facecolor("white")
    ax.set_xticks([]); ax.set_yticks([])
    for sp in ax.spines.values():sp.set_visible(False)
    ax.text(.07,.73,label,transform=ax.transAxes,color=muted,fontsize=11)
    ax.text(.07,.28,value,transform=ax.transAxes,color=ink,fontsize=20,weight="bold")
ax=fig.add_axes([.087,.18,.55,.43],facecolor="white")
g=daily.groupby("date_key")[["posted_debit_cents","posted_credit_cents"]].sum()/100
ax.plot(g.index,g.posted_debit_cents,color=blue,label="Debit",linewidth=1.7)
ax.plot(g.index,g.posted_credit_cents,color=aqua,label="Credit",linewidth=1.7)
ax.yaxis.set_major_formatter(FuncFormatter(lambda x,_:f"{x/1e6:.2f}m"))
ax.set_title("Daily posted value (CHF)",loc="left",pad=14,color=ink)
ax.legend(loc="upper right",frameon=False,ncol=2)
ax.grid(axis="y",alpha=.2); ax.set_axisbelow(True)
for sp in ax.spines.values():sp.set_visible(False)
ax2=fig.add_axes([.71,.18,.245,.43],facecolor="white")
c=fact.groupby("channel").size().sort_values()
ax2.barh(c.index,c.values,color=aqua,height=.52)
ax2.set_title("Transactions by channel",loc="left",pad=14,color=ink)
ax2.xaxis.set_major_formatter(FuncFormatter(lambda x,_:f"{x/1000:.0f}k"))
ax2.grid(axis="x",alpha=.2); ax2.set_axisbelow(True)
for sp in ax2.spines.values():sp.set_visible(False)
fig.text(.055,.065,"Preview only — not a Power BI screenshot. Posted totals exclude pending and declined transactions.",fontsize=10,color=muted)
fig.savefig(args.out,dpi=140,bbox_inches="tight",pad_inches=.35)
