# Cell-Site Traffic Simulator

[![tests](https://github.com/aiman-alfahad/cell-site-traffic-sim/actions/workflows/tests.yml/badge.svg)](https://github.com/aiman-alfahad/cell-site-traffic-sim/actions/workflows/tests.yml) ![Python](https://img.shields.io/badge/python-3.10%2B-blue) ![License: MIT](https://img.shields.io/badge/license-MIT-green)

A Python simulation of a three-sector mobile base station (4G LTE or 5G NR) serving a
population of subscribers over a day or a week. It models **who is connected**, **what kind
of data they use**, **how much traffic the site carries minute by minute**, **when the busy
hour happens**, and **what that does to quality of service** (latency, user throughput,
congestion). It ends with a **capacity-dimensioning** study: how many subscribers a site can
carry before it needs an upgrade.

Author: **Aiman Mohammed Ali Al-Fahad** (M.Sc. Networks & Telecommunications)

### ▶ Live demo: https://aiman-alfahad.github.io/cell-site-traffic-sim/

An interactive browser version of the same model: choose the area, 4G or 5G, the number of
subscribers and their daily data, switch on a football match, and watch users, traffic mix,
sector loads, latency and the 24-hour busy-hour curve change live (English / Arabic).

[![Interactive simulator](docs/screenshot.png)](https://aiman-alfahad.github.io/cell-site-traffic-sim/)

![Daily traffic profile](results/residential_4g_week/daily_profile.png)

## What the model does

| Layer | Model |
|---|---|
| **Site & radio** | 3 sectors x 120°. 4G: four LTE carriers (60 MHz) per sector, ~98 Mbps/sector. 5G: adds NR n78 100 MHz TDD (74% DL, 5.4 bit/s/Hz avg), ~498 Mbps/sector. Capacity = bandwidth x spectral efficiency x DL ratio. |
| **Demand** | Daily volume per subscriber (GB/day) spread over 24 h with area-specific diurnal profiles (residential, business, university, highway), weekday/weekend factors, and optional live events (e.g. a football match, +45% at 20:00-22:00). |
| **Services** | Seven service classes with typical per-session rates: video 3 Mbps, social 1.2, web 0.8, downloads 6, voice/video calls 0.6, gaming 0.15, messaging 0.05. The service mix shifts with time of day (night-time updates, evening video). |
| **Randomness** | Every minute and every sector, the number of active sessions per service is drawn from a Poisson distribution (Monte Carlo, seeded). Sectors carry unequal shares (40/35/25%). |
| **QoS** | Utilisation rho = demand / capacity. Served traffic capped at capacity; excess is unserved. Latency follows a queueing-style curve base + k·rho/(1-rho). Throughput for a newly arriving user = share of spare capacity + fair share among heavy sessions, capped by the technology's peak user rate. |
| **KPIs** | Daily volume (total and per service), time-consistent busy hour, quietest hour, peak-to-average ratio, busy-hour utilisation per sector, p95 latency, median user throughput, minutes above 80% load, congested minutes. |
| **Planning** | Maximum subscribers at the 80% busy-hour threshold, and years until upgrade under annual traffic growth. |

## Install as a package

```bash
pip install git+https://github.com/aiman-alfahad/cell-site-traffic-sim.git
```

or download the latest version from [Releases](https://github.com/aiman-alfahad/cell-site-traffic-sim/releases).

## Example results (residential area, 2,000 subscribers, 0.8 GB/sub/day, 7 days, match on Friday)

| KPI | 4G LTE site | 5G NR + 4G site |
|---|---|---|
| Site capacity | 294 Mbps | 1,493 Mbps |
| Busy hour | 20:00-21:00 | 20:00-21:00 |
| Quietest hour | 04:00-05:00 (26 Mbps) | same |
| Busy-hour utilisation, busiest sector | **118%** (congested) | **23%** |
| Busy-hour p95 latency | 319 ms | 14 ms |
| Median throughput for a new user at busy hour | 3.4 Mbps | 214 Mbps |
| Congested minutes over the week | 1,847 (~4.4 h/day) | 0 |
| Average data served per day | 1,619 GB | 1,664 GB |
| Max subscribers at 80% busy-hour load | ~1,460 | ~7,415 |
| Years to upgrade at 20%/yr traffic growth | already over threshold | ~7.2 |

About 62% of the volume is video streaming. The 4G site is undersized for this population
in its busiest sector, which is exactly the situation where an operator would add carriers,
split sectors, or deploy a 5G layer. The difference in served volume (~45 GB/day) is traffic
the 4G site could not carry at the busy hour.

| | |
|---|---|
| ![One week](results/residential_4g_week/week.png) | ![Service mix](results/residential_4g_week/service_mix.png) |
| ![QoS](results/residential_4g_week/qos.png) | ![Dimensioning](results/residential_4g_week/dimensioning.png) |

![Sector heatmap](results/residential_4g_week/sector_heatmap.png)

A business district behaves very differently: the busy hour moves to 10:00-11:00 and weekend
traffic drops by more than half (see `results/business_4g_day/`).

## Run it

```bash
pip install -r requirements.txt

python run_simulation.py                                         # residential 4G, 1 day
python run_simulation.py --tech 5g --subs 6000 --days 7          # bigger 5G site, one week
python run_simulation.py --area business --event-days 2 --out results/business_event
python -m unittest discover tests                                # checks
```

Each run writes `kpis.json`, a per-minute per-sector CSV (`timeseries_per_sector.csv.gz`)
and the figures to the `--out` folder.

Use it as a library:

```python
from celltraffic import Scenario, run, summarize
df = run(Scenario(area="university", tech="5g", subscribers=5000, days=7))
print(summarize(df))
```

## Project layout

```
celltraffic/
  config.py     carriers, technologies, services, area profiles
  traffic.py    diurnal demand, service mix, events, Poisson sessions
  cell.py       capacity, utilisation, latency and throughput model
  simulate.py   minute-by-minute Monte-Carlo simulation of the site
  kpis.py       KPIs, busy hour, dimensioning and upgrade forecast
  plots.py      figures
run_simulation.py   command-line entry point
tests/              unit tests
results/            example outputs
docs/index.html     interactive browser demo (GitHub Pages), same assumptions as celltraffic/
```

## Assumptions and limits

The numbers are engineering averages chosen to be realistic, not measurements from a real
network or vendor specifications. The model is downlink only, treats each sector as one
shared resource (no per-user radio conditions, scheduler or mobility), and uses a simplified
queueing latency curve. Natural extensions: SINR-based per-user spectral efficiency,
proportional-fair scheduling, uplink, handovers between sectors, and fitting the profiles to
real operator counters (PRB utilisation, RRC users, DL volume).

## License

MIT
