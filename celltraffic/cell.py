"""Cell capacity model: utilisation, served traffic, latency and user throughput."""
from dataclasses import dataclass

import numpy as np


@dataclass
class CellState:
    utilisation: float
    served_mbps: float
    unserved_mbps: float
    latency_ms: float
    new_user_mbps: float
    blocked_pct: float


def evaluate_cell(demand_mbps: float, heavy_sessions: int, capacity_mbps: float,
                  base_latency_ms: float, peak_user_mbps: float) -> CellState:
    """Evaluate one sector for one time step.

    * utilisation rho = demand / capacity (resource-block load proxy)
    * served traffic is capped at capacity; the rest is unserved (users see slowdown)
    * latency grows like a single-server queue, base + k * rho / (1 - rho), capped
      near saturation so the number stays finite
    * the throughput a newly arriving user would get combines half of the spare
      capacity with a fair share among bandwidth-heavy sessions, capped by the
      device/technology peak rate
    """
    rho = demand_mbps / capacity_mbps if capacity_mbps > 0 else np.inf
    served = min(demand_mbps, capacity_mbps)
    unserved = max(0.0, demand_mbps - capacity_mbps)
    latency = base_latency_ms + 6.0 * rho / (1.0 - min(rho, 0.97))
    spare = max(0.0, capacity_mbps - demand_mbps)
    new_user = min(peak_user_mbps, 0.5 * spare + capacity_mbps / max(1, heavy_sessions))
    blocked = (1.0 - 1.0 / rho) * 100.0 if rho > 1 else 0.0
    return CellState(rho, served, unserved, latency, new_user, blocked)
