"""Figures for simulation results."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from .config import PLANNING_THRESHOLD, SERVICES, TECHNOLOGIES
from .kpis import busy_hour_utilisation, max_subscribers
from .simulate import site_timeseries

plt.rcParams.update({"figure.dpi": 110, "axes.grid": True, "grid.alpha": 0.3,
                     "axes.spines.top": False, "axes.spines.right": False})


def _smooth(x, n=15):
    if len(x) < n:
        return np.asarray(x)
    x = np.asarray(x, dtype=float)
    pad = n // 2
    xp = np.concatenate((x[-pad:], x, x[:pad]))      # a day wraps around midnight
    return np.convolve(xp, np.ones(n) / n, mode="same")[pad:pad + len(x)]


def plot_daily_profile(df, path, day=0):
    site = site_timeseries(df)
    d = site[site["day"] == day]
    hrs = d["minute"] / 60
    cap = d["capacity_mbps"].iloc[0]
    fig, ax = plt.subplots(figsize=(10, 4.2))
    ax.plot(hrs, d["demand_mbps"], lw=0.6, alpha=0.35, color="#3b82f6", label="Demand (1-min)")
    ax.plot(hrs, _smooth(d["demand_mbps"].values), lw=2, color="#1d4ed8", label="Demand (15-min avg)")
    ax.axhline(cap, ls="--", color="#e5484d", label=f"Site capacity {cap:.0f} Mbps")
    ax.axhline(cap * PLANNING_THRESHOLD, ls=":", color="#f18d13", label="80% planning threshold")
    hourly = d.groupby("hour")["demand_mbps"].mean()
    bh = int(hourly.idxmax())
    ax.axvspan(bh, bh + 1, color="#f18d13", alpha=0.15, label=f"Busy hour {bh:02d}:00")
    ax.set_xlim(0, 24); ax.set_xticks(range(0, 25, 2))
    ax.set_xlabel("Hour of day"); ax.set_ylabel("Downlink traffic (Mbps)")
    sc = df.attrs["scenario"]
    ax.set_title(f"Daily traffic profile - {sc.area}, {TECHNOLOGIES[sc.tech].name}, "
                 f"{sc.subscribers:,} subscribers ({d['weekday'].iloc[0]})")
    ax.legend(loc="upper left", fontsize=8)
    fig.tight_layout(); fig.savefig(path); plt.close(fig)


def plot_service_mix(df, path, day=0):
    site = site_timeseries(df)
    d = site[site["day"] == day]
    hourly = d.groupby("hour")[[f"dl_{s.key}_mbps" for s in SERVICES]].mean()
    fig, ax = plt.subplots(figsize=(10, 4.2))
    ax.stackplot(hourly.index + 0.5, hourly.T.values, labels=[s.label for s in SERVICES],
                 colors=[s.color for s in SERVICES], alpha=0.9)
    ax.set_xlim(0, 24); ax.set_xticks(range(0, 25, 2))
    ax.set_xlabel("Hour of day"); ax.set_ylabel("Mean downlink traffic (Mbps)")
    ax.set_title("Traffic by service type over the day")
    ax.legend(loc="upper left", fontsize=8, ncol=2)
    fig.tight_layout(); fig.savefig(path); plt.close(fig)


def plot_sector_heatmap(df, path):
    pivot = df.groupby(["sector", "hour"])["utilisation"].mean().unstack() * 100
    fig, ax = plt.subplots(figsize=(10, 2.6))
    im = ax.imshow(pivot.values, aspect="auto", cmap="RdYlGn_r", vmin=0, vmax=110)
    ax.set_yticks(range(len(pivot.index)), [f"Sector {s}" for s in pivot.index])
    ax.set_xticks(range(0, 24, 2), [f"{h:02d}" for h in range(0, 24, 2)])
    ax.set_xlabel("Hour of day"); ax.grid(False)
    ax.set_title("Mean sector utilisation (%)")
    fig.colorbar(im, ax=ax, pad=0.01)
    fig.tight_layout(); fig.savefig(path); plt.close(fig)


def plot_qos(df, path, day=0):
    d = df[df["day"] == day]
    worst = d.groupby("minute").agg(lat=("latency_ms", "max"), thr=("new_user_mbps", "min"))
    hrs = worst.index / 60
    fig, ax1 = plt.subplots(figsize=(10, 4))
    ax1.plot(hrs, _smooth(worst["lat"].values), color="#e5484d", lw=2, label="Latency, busiest sector (ms)")
    ax1.set_ylabel("Latency (ms)", color="#e5484d")
    ax2 = ax1.twinx()
    ax2.plot(hrs, _smooth(worst["thr"].values), color="#10b981", lw=2, label="New-user throughput (Mbps)")
    ax2.set_ylabel("Throughput for a new user (Mbps)", color="#10b981")
    ax2.grid(False)
    ax1.set_xlim(0, 24); ax1.set_xticks(range(0, 25, 2)); ax1.set_xlabel("Hour of day")
    ax1.set_title("Quality of service: latency rises and speed drops at the busy hour")
    fig.tight_layout(); fig.savefig(path); plt.close(fig)


def plot_week(df, path):
    site = site_timeseries(df)
    hourly = site.groupby(["day", "hour"]).agg(dem=("demand_mbps", "mean"), cap=("capacity_mbps", "first"),
                                               wd=("weekday", "first"), ev=("event", "first")).reset_index()
    x = hourly["day"] * 24 + hourly["hour"] + 0.5
    fig, ax = plt.subplots(figsize=(11, 4))
    ax.plot(x, hourly["dem"], color="#1d4ed8", lw=1.8, label="Hourly mean demand")
    ax.axhline(hourly["cap"].iloc[0], ls="--", color="#e5484d", label="Site capacity")
    for day, g in hourly.groupby("day"):
        if g["ev"].iloc[0]:
            ax.axvspan(day * 24 + 20, day * 24 + 22, color="#e5484d", alpha=0.15)
            ax.text(day * 24 + 21, hourly["cap"].iloc[0] * 1.02, "match", ha="center", fontsize=8, color="#e5484d")
    days = sorted(hourly["day"].unique())
    ax.set_xticks([d * 24 + 12 for d in days], [hourly[hourly["day"] == d]["wd"].iloc[0] for d in days])
    ax.set_xlim(0, len(days) * 24); ax.set_ylabel("Downlink traffic (Mbps)")
    ax.set_title("One week of traffic (weekend and live-event effects)")
    ax.legend(loc="upper left", fontsize=8)
    fig.tight_layout(); fig.savefig(path); plt.close(fig)


def plot_dimensioning(path, area="residential", gb_per_sub_day=0.8, max_subs=12000):
    subs = np.arange(250, max_subs + 1, 250)
    fig, ax = plt.subplots(figsize=(10, 4.2))
    for tech, color in (("4g", "#f18d13"), ("5g", "#1d4ed8")):
        u = busy_hour_utilisation(tech, area, subs, gb_per_sub_day) * 100
        ax.plot(subs, u, lw=2, color=color, label=TECHNOLOGIES[tech].name)
        lim = max_subscribers(tech, area, gb_per_sub_day)
        if lim <= max_subs:
            ax.axvline(lim, color=color, ls=":", lw=1)
            ax.text(lim + 120, 150 if tech == "5g" else 120, f"max ~{lim:,} subs", color=color, fontsize=9, va="top")
    ax.axhline(PLANNING_THRESHOLD * 100, ls="--", color="#e5484d", label="80% upgrade threshold")
    ax.set_ylim(0, 160); ax.set_xlabel("Subscribers served by the site")
    ax.set_ylabel("Busy-hour utilisation, busiest sector (%)")
    ax.set_title(f"Capacity dimensioning - {area}, {gb_per_sub_day} GB/subscriber/day")
    ax.legend(loc="lower right", fontsize=8)
    fig.tight_layout(); fig.savefig(path); plt.close(fig)
