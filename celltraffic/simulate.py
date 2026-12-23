"""Minute-by-minute Monte-Carlo simulation of a three-sector cell site."""
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from .cell import evaluate_cell
from .config import AREAS, SERVICES, TECHNOLOGIES
from .traffic import expected_site_demand_mbps, sample_sessions, service_mix

HEAVY = ("video", "download", "social")
WEEKDAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")


@dataclass
class Scenario:
    name: str = "baseline"
    area: str = "residential"
    tech: str = "4g"
    subscribers: int = 2000
    gb_per_sub_day: float = 0.8
    days: int = 1
    start_weekday: int = 0                    # 0 = Monday
    weekend_days: tuple = (5, 6)              # Sat, Sun (edit for Fri/Sat weekends)
    event_days: tuple = ()                    # day indices with a big live event
    sector_split: tuple = (0.40, 0.35, 0.25)  # share of site traffic per sector
    step_min: int = 1
    seed: int = 7

    def validate(self):
        if self.area not in AREAS:
            raise ValueError(f"unknown area {self.area!r}; choose from {list(AREAS)}")
        if self.tech not in TECHNOLOGIES:
            raise ValueError(f"unknown tech {self.tech!r}; choose from {list(TECHNOLOGIES)}")
        if abs(sum(self.sector_split) - 1.0) > 1e-6:
            raise ValueError("sector_split must sum to 1")
        if self.subscribers <= 0 or self.gb_per_sub_day <= 0 or self.days <= 0:
            raise ValueError("subscribers, gb_per_sub_day and days must be positive")


def run(sc: Scenario) -> pd.DataFrame:
    """Simulate the scenario; returns one row per (time step, sector)."""
    sc.validate()
    rng = np.random.default_rng(sc.seed)
    tech = TECHNOLOGIES[sc.tech]
    cap = tech.sector_capacity_mbps
    minutes = np.arange(0, 1440, sc.step_min)
    rows = []
    for day in range(sc.days):
        weekday = (sc.start_weekday + day) % 7
        weekend = weekday in sc.weekend_days
        event = day in sc.event_days
        site_mean = expected_site_demand_mbps(minutes, sc.area, sc.subscribers,
                                              sc.gb_per_sub_day, weekend, event)
        for i, minute in enumerate(minutes):
            hour = int(minute // 60)
            mix = service_mix(hour, sc.area, event)
            for s, share in enumerate(sc.sector_split):
                sessions = sample_sessions(rng, site_mean[i] * share, mix)
                demand_by_svc = {svc.key: sessions[svc.key] * svc.rate_mbps for svc in SERVICES}
                demand = sum(demand_by_svc.values())
                active = sum(sessions.values())
                heavy = sum(sessions[k] for k in HEAVY)
                st = evaluate_cell(demand, heavy, cap, tech.base_latency_ms, tech.peak_user_mbps)
                # RRC-connected users: active ones plus idle-but-attached background
                connected = min(int(sc.subscribers * share),
                                int(round(active * 1.6 + sc.subscribers * share * 0.02)))
                row = {
                    "day": day, "weekday": WEEKDAYS[weekday], "weekend": weekend, "event": event,
                    "minute": int(minute), "hour": hour, "sector": s + 1,
                    "capacity_mbps": cap, "demand_mbps": demand, "served_mbps": st.served_mbps,
                    "unserved_mbps": st.unserved_mbps, "utilisation": st.utilisation,
                    "latency_ms": st.latency_ms, "new_user_mbps": st.new_user_mbps,
                    "blocked_pct": st.blocked_pct, "active_sessions": active,
                    "connected_users": connected,
                }
                for k, v in demand_by_svc.items():
                    row[f"dl_{k}_mbps"] = v
                rows.append(row)
    df = pd.DataFrame(rows)
    df["t_hours"] = df["day"] * 24 + df["minute"] / 60.0
    df.attrs["scenario"] = sc
    return df


def site_timeseries(df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate the three sectors into site-level values per time step."""
    svc_cols = [c for c in df.columns if c.startswith("dl_")]
    agg = {c: "sum" for c in ["capacity_mbps", "demand_mbps", "served_mbps", "unserved_mbps",
                              "active_sessions", "connected_users"] + svc_cols}
    agg.update({"latency_ms": "max", "utilisation": "max", "new_user_mbps": "min",
                "hour": "first", "minute": "first", "weekday": "first", "event": "first"})
    out = df.groupby(["day", "t_hours"], as_index=False).agg(agg)
    out = out.rename(columns={"utilisation": "max_sector_utilisation",
                              "latency_ms": "worst_latency_ms",
                              "new_user_mbps": "worst_new_user_mbps"})
    out["site_utilisation"] = out["demand_mbps"] / out["capacity_mbps"]
    return out
