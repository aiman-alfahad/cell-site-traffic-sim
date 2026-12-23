#!/usr/bin/env python3
"""Run one cell-site traffic scenario and save KPIs, CSV data and figures.

Examples
--------
python run_simulation.py                                  # residential 4G, 1 day
python run_simulation.py --tech 5g --subs 6000 --days 7
python run_simulation.py --area business --event-days 2 --out results/business
"""
import argparse
import json
from pathlib import Path

from celltraffic import Scenario, run, summarize
from celltraffic import plots
from celltraffic.config import AREAS, TECHNOLOGIES
from celltraffic.kpis import max_subscribers, years_until_upgrade


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--name", default="scenario")
    p.add_argument("--area", choices=list(AREAS), default="residential")
    p.add_argument("--tech", choices=list(TECHNOLOGIES), default="4g")
    p.add_argument("--subs", type=int, default=2000, help="subscribers served by the site")
    p.add_argument("--gb", type=float, default=0.8, help="data per subscriber per day (GB)")
    p.add_argument("--days", type=int, default=1)
    p.add_argument("--event-days", type=int, nargs="*", default=[],
                   help="day indices with a live event (e.g. football match 20:00-22:00)")
    p.add_argument("--seed", type=int, default=7)
    p.add_argument("--out", default="results/scenario")
    a = p.parse_args()

    sc = Scenario(name=a.name, area=a.area, tech=a.tech, subscribers=a.subs,
                  gb_per_sub_day=a.gb, days=a.days, event_days=tuple(a.event_days), seed=a.seed)
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    df = run(sc)
    kpi = summarize(df)
    kpi["max_subscribers_at_80pct"] = max_subscribers(a.tech, a.area, a.gb)
    kpi["years_to_upgrade_at_20pct_growth"] = round(years_until_upgrade(a.tech, a.area, a.subs, a.gb), 1)

    df.to_csv(out / "timeseries_per_sector.csv.gz", index=False)
    (out / "kpis.json").write_text(json.dumps(kpi, indent=2))
    plots.plot_daily_profile(df, out / "daily_profile.png")
    plots.plot_service_mix(df, out / "service_mix.png")
    plots.plot_sector_heatmap(df, out / "sector_heatmap.png")
    plots.plot_qos(df, out / "qos.png")
    if a.days > 1:
        plots.plot_week(df, out / "week.png")
    plots.plot_dimensioning(out / "dimensioning.png", area=a.area, gb_per_sub_day=a.gb)
    print(json.dumps(kpi, indent=2))
    print(f"\nSaved results to {out}/")


if __name__ == "__main__":
    main()
