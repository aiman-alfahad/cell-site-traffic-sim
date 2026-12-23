"""Radio, service and area configuration for the cell-site traffic simulator.

All figures are engineering averages chosen to be realistic, not vendor
specifications. They are kept in one place so they are easy to review and tune.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class Carrier:
    """One radio carrier deployed on every sector of the site."""

    name: str
    bandwidth_mhz: float
    spectral_eff: float      # average downlink cell spectral efficiency, bit/s/Hz
    dl_ratio: float = 1.0    # share of air time used for downlink (TDD); 1.0 for FDD

    @property
    def capacity_mbps(self) -> float:
        return self.bandwidth_mhz * self.spectral_eff * self.dl_ratio


@dataclass(frozen=True)
class Technology:
    """A site configuration: carriers per sector, number of sectors, latency floor."""

    name: str
    carriers: tuple
    base_latency_ms: float
    peak_user_mbps: float
    sectors: int = 3

    @property
    def sector_capacity_mbps(self) -> float:
        return sum(c.capacity_mbps for c in self.carriers)

    @property
    def site_capacity_mbps(self) -> float:
        return self.sector_capacity_mbps * self.sectors


_LTE_CARRIERS = (
    Carrier("LTE B3 1800 MHz", 20, 1.7),
    Carrier("LTE B1 2100 MHz", 20, 1.7),
    Carrier("LTE B8 900 MHz", 10, 1.5),
    Carrier("LTE B20 800 MHz", 10, 1.5),
)

TECHNOLOGIES = {
    "4g": Technology("4G LTE (4 carriers, 60 MHz)", _LTE_CARRIERS, base_latency_ms=25, peak_user_mbps=60),
    "5g": Technology(
        "5G NR n78 100 MHz + 4G layer",
        (Carrier("NR n78 3.5 GHz TDD", 100, 5.4, dl_ratio=0.74),) + _LTE_CARRIERS,
        base_latency_ms=12,
        peak_user_mbps=400,
    ),
}


@dataclass(frozen=True)
class Service:
    key: str
    label: str
    rate_mbps: float          # average throughput of one active session
    color: str


SERVICES = (
    Service("video", "Video streaming", 3.0, "#e4572e"),
    Service("social", "Social media", 1.2, "#3b82f6"),
    Service("web", "Web browsing", 0.8, "#10b981"),
    Service("download", "Downloads & updates", 6.0, "#a855f7"),
    Service("calls", "Voice & video calls", 0.6, "#f59e0b"),
    Service("gaming", "Online gaming", 0.15, "#ec4899"),
    Service("messaging", "Messaging", 0.05, "#64748b"),
)

# Share of downlink *volume* per service, before time-of-day and area adjustments.
BASE_MIX = {
    "video": 0.58, "social": 0.17, "web": 0.09, "download": 0.07,
    "calls": 0.05, "gaming": 0.02, "messaging": 0.02,
}


@dataclass(frozen=True)
class AreaProfile:
    key: str
    label: str
    hourly_weights: tuple     # relative traffic for hours 00..23
    weekend_factor: float     # traffic multiplier on weekend days


AREAS = {
    "residential": AreaProfile(
        "residential", "Residential",
        (30, 20, 14, 10, 9, 11, 20, 35, 48, 55, 60, 64, 68, 66, 64, 66, 72, 80, 88, 95, 100, 98, 85, 55),
        weekend_factor=1.10,
    ),
    "business": AreaProfile(
        "business", "Business district",
        (12, 8, 6, 5, 5, 7, 18, 45, 75, 92, 100, 98, 90, 95, 96, 92, 80, 60, 45, 38, 34, 30, 24, 16),
        weekend_factor=0.45,
    ),
    "university": AreaProfile(
        "university", "University campus",
        (15, 10, 7, 5, 5, 6, 12, 35, 70, 90, 98, 100, 92, 96, 94, 85, 65, 50, 45, 42, 40, 36, 30, 22),
        weekend_factor=0.40,
    ),
    "highway": AreaProfile(
        "highway", "Highway / commuter road",
        (20, 14, 10, 9, 12, 25, 60, 95, 85, 60, 55, 58, 62, 60, 62, 75, 95, 100, 80, 55, 45, 38, 32, 25),
        weekend_factor=0.80,
    ),
}

# Load thresholds commonly used for capacity planning.
PLANNING_THRESHOLD = 0.80   # busy-hour utilisation that triggers an upgrade
