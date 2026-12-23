"""Traffic demand model: diurnal profile, weekly pattern, service mix and events."""
import numpy as np

from .config import AREAS, BASE_MIX, SERVICES

MB_PER_GB = 1000.0
BITS_PER_BYTE = 8.0


def service_mix(hour: int, area: str, event: bool = False) -> dict:
    """Return the share of downlink volume per service for a given hour."""
    m = dict(BASE_MIX)
    if hour >= 18:                      # evening: more video, less browsing/downloads
        m["video"] += 0.08; m["web"] -= 0.04; m["download"] -= 0.04
    if 1 <= hour < 6:                   # night: OS/app updates dominate
        m["download"] += 0.15; m["video"] -= 0.12; m["social"] -= 0.03
    if area == "business" and 8 <= hour < 17:
        m["web"] += 0.08; m["calls"] += 0.04; m["video"] -= 0.12
    if area == "university" and 8 <= hour < 17:
        m["social"] += 0.05; m["web"] += 0.04; m["video"] -= 0.09
    if area == "highway":
        m["calls"] += 0.04; m["video"] -= 0.04
    if event and 20 <= hour < 22:       # live match: streaming and social spike
        m["video"] += 0.08; m["social"] += 0.04
        m["web"] -= 0.04; m["download"] -= 0.06; m["calls"] -= 0.02
    m = {k: max(v, 0.005) for k, v in m.items()}
    total = sum(m.values())
    return {k: v / total for k, v in m.items()}


def event_multiplier(hour: int, event: bool) -> float:
    """Extra load during a big live event (e.g. a football match 20:00-22:00)."""
    if not event:
        return 1.0
    if 20 <= hour < 22:
        return 1.45
    if hour in (19, 22):
        return 1.15
    return 1.0


def hourly_weights(area: str) -> np.ndarray:
    w = np.asarray(AREAS[area].hourly_weights, dtype=float)
    return w / w.sum()


def expected_site_demand_mbps(minute_of_day: np.ndarray, area: str, subscribers: int,
                              gb_per_sub_day: float, weekend: bool = False,
                              event: bool = False) -> np.ndarray:
    """Mean downlink demand of the whole site (Mbit/s) at each minute of the day.

    The hourly weights are treated as the mean of each hour and linearly
    interpolated (cyclically) so the curve is smooth at minute resolution.
    Daily volume per subscriber is preserved: integrating the curve over a day
    gives subscribers * gb_per_sub_day (before event and weekend factors).
    """
    w = hourly_weights(area)
    hours_mid = np.arange(24) + 0.5
    t = (np.asarray(minute_of_day) / 60.0)
    xp = np.concatenate(([hours_mid[-1] - 24], hours_mid, [hours_mid[0] + 24]))
    fp = np.concatenate(([w[-1]], w, [w[0]]))
    weight_now = np.interp(t, xp, fp)
    daily_megabits = subscribers * gb_per_sub_day * MB_PER_GB * BITS_PER_BYTE
    demand = daily_megabits * weight_now / 3600.0
    if weekend:
        demand = demand * AREAS[area].weekend_factor
    hours = np.floor(t).astype(int) % 24
    demand = demand * np.array([event_multiplier(h, event) for h in hours])
    return demand


def sample_sessions(rng: np.random.Generator, mean_demand_mbps: float, mix: dict) -> dict:
    """Draw the number of concurrent active sessions per service (Poisson)."""
    sessions = {}
    for svc in SERVICES:
        lam = mean_demand_mbps * mix[svc.key] / svc.rate_mbps
        sessions[svc.key] = int(rng.poisson(lam)) if lam > 0 else 0
    return sessions
