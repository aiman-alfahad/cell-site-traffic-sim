"""Key performance indicators and capacity dimensioning."""
import numpy as np
import pandas as pd

from .config import PLANNING_THRESHOLD, SERVICES, TECHNOLOGIES
from .simulate import Scenario, site_timeseries
from .traffic import expected_site_demand_mbps


def summarize(df: pd.DataFrame) -> dict:
    """Operator-style KPIs for a simulation run."""
    sc: Scenario = df.attrs["scenario"]
    site = site_timeseries(df)
    step_s = sc.step_min * 60
    # Data volume (GB): Mbit/s * seconds / 8 / 1000
    served_gb = site["served_mbps"].sum() * step_s / 8000
    per_svc = {s.label: round(site[f"dl_{s.key}_mbps"].sum() * step_s / 8000 / sc.days, 1)
               for s in SERVICES}
    hourly = site.groupby("hour")["demand_mbps"].mean()
    busy_hour = int(hourly.idxmax())          # time-consistent busy hour (ITU-T E.500 idea)
    quiet_hour = int(hourly.idxmin())
    bh = df[df["hour"] == busy_hour]
    sector_bh = bh.groupby("sector")["utilisation"].mean()
    minutes_over_80 = int((site["max_sector_utilisation"] > PLANNING_THRESHOLD).sum() * sc.step_min)
    minutes_congested = int((site["max_sector_utilisation"] > 1.0).sum() * sc.step_min)
    return {
        "scenario": sc.name,
        "area": sc.area,
        "technology": TECHNOLOGIES[sc.tech].name,
        "site_capacity_mbps": round(TECHNOLOGIES[sc.tech].site_capacity_mbps, 1),
        "subscribers": sc.subscribers,
        "days_simulated": sc.days,
        "avg_daily_served_GB": round(served_gb / sc.days, 1),
        "avg_daily_GB_by_service": per_svc,
        "busy_hour": f"{busy_hour:02d}:00-{busy_hour + 1:02d}:00",
        "quietest_hour": f"{quiet_hour:02d}:00-{quiet_hour + 1:02d}:00",
        "busy_hour_site_demand_mbps": round(float(hourly.max()), 1),
        "quiet_hour_site_demand_mbps": round(float(hourly.min()), 1),
        "peak_to_average_ratio": round(float(hourly.max() / hourly.mean()), 2),
        "busy_hour_sector_utilisation_pct": {f"sector_{k}": round(v * 100, 1) for k, v in sector_bh.items()},
        "busy_hour_p95_latency_ms": round(float(bh["latency_ms"].quantile(0.95)), 1),
        "busy_hour_median_new_user_mbps": round(float(bh["new_user_mbps"].median()), 1),
        "minutes_above_80pct_load": minutes_over_80,
        "minutes_congested": minutes_congested,
        "peak_connected_users": int(site["connected_users"].max()),
        "peak_active_sessions": int(site["active_sessions"].max()),
    }


def busy_hour_utilisation(tech: str, area: str, subscribers, gb_per_sub_day: float,
                          busiest_sector_share: float = 0.40) -> np.ndarray:
    """Expected busy-hour utilisation of the busiest sector (deterministic)."""
    minutes = np.arange(1440)
    cap = TECHNOLOGIES[tech].sector_capacity_mbps
    subs = np.atleast_1d(subscribers).astype(float)
    peak_per_sub = expected_site_demand_mbps(minutes, area, 1, gb_per_sub_day).reshape(24, 60).mean(1).max()
    return subs * peak_per_sub * busiest_sector_share / cap


def max_subscribers(tech: str, area: str, gb_per_sub_day: float,
                    threshold: float = PLANNING_THRESHOLD, busiest_sector_share: float = 0.40) -> int:
    """Largest subscriber base the site can carry before the upgrade threshold."""
    per_sub = busy_hour_utilisation(tech, area, 1, gb_per_sub_day, busiest_sector_share)[0]
    return int(threshold / per_sub)


def years_until_upgrade(tech: str, area: str, subscribers: int, gb_per_sub_day: float,
                        annual_growth: float = 0.20, horizon: int = 15) -> float:
    """Years until busy-hour load crosses the planning threshold, given traffic growth."""
    u0 = busy_hour_utilisation(tech, area, subscribers, gb_per_sub_day)[0]
    if u0 >= PLANNING_THRESHOLD:
        return 0.0
    years = np.log(PLANNING_THRESHOLD / u0) / np.log(1 + annual_growth)
    return float(min(years, horizon))
