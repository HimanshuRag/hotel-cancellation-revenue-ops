# Hotel Cancellation and Revenue Operations

Business analyst case study on real hotel bookings: where cancellations put revenue at risk, which data-quality issues must be resolved before a policy change, and how an overbooking buffer and pre-arrival confirmation behave under explicit scenario assumptions.

## Executive summary

The extract contains **119,390** bookings across a City Hotel and a Resort Hotel. After removing **180** zero-guest bookings and **2** ADR outliers, the cleaned set has **119,208** bookings and a cancellation rate of **37.08%**. Revenue at risk on cleaned canceled and no-show bookings is **16,721,837.12**.

The City Hotel cancels at **41.79%**, against **27.77%** at the Resort Hotel. Online TA accounts for **61.16%** of cleaned revenue at risk. Non Refund deposits cancel at **99.36%**, which is not credible for a deposit equal to the full stay and should be investigated with PMS and Finance before deposit policy is changed.

A conservative overbooking buffer of **50%** of expected cancellations after T-7 produces scenario net protected revenue of **163,016.48** when a walk costs **1.0x** ADR, and **95,913.57** when a walk costs **3.0x** ADR. These scenario results are not observed savings.

## Key verified metrics

| Metric | Value |
|---|---:|
| Gross bookings | 119,390 |
| Gross cancellation rate | 37.04% |
| Cleaned bookings | 119,208 |
| Cleaned cancellation rate | 37.08% |
| Cleaned revenue at risk | 16,721,837.12 |
| Cleaned realized revenue | 25,986,976.03 |
| City Hotel cancellation rate | 41.79% |
| Resort Hotel cancellation rate | 27.77% |
| City Hotel revenue at risk | 10,879,659.78 |
| Resort Hotel revenue at risk | 5,842,177.34 |
| City Hotel net realized ADR | 106.98 |
| Resort Hotel net realized ADR | 96.83 |
| City Hotel proxy RevPAR | 80.08 |
| Resort Hotel proxy RevPAR | 77.71 |
| Online TA share of revenue at risk | 61.16% |
| Groups cancellation rate | 61.11% |
| Direct cancellation rate | 15.37% |
| TA/TO channel cancellation rate | 41.06% |
| New guest cancellation rate | 37.81% |
| Repeat guest cancellation rate | 14.65% |
| Non Refund cancellation rate (gross) | 99.36% |
| Non Refund bookings (gross) | 14,587 |
| High-risk cohort bookings | 16,597 |
| High-risk cohort cancellation rate | 49.59% |
| City lead time 366+ cancellation rate | 71.11% |
| Resort lead time 366+ cancellation rate | 46.62% |
| Overbooking net, 50% buffer, 1.0x walk | 163,016.48 |
| Overbooking net, 50% buffer, 3.0x walk | 95,913.57 |

All figures above are produced by `src/run_analysis.py` and stored in `outputs/tables/pipeline_summary.json`.

## Charts

![Cancellation and revenue at risk by segment](outputs/charts/01_cancellation_and_revenue_at_risk_by_segment.svg)

![Lead time cancellation curve](outputs/charts/02_lead_time_cancellation_curve_city_vs_resort.svg)

![Deposit anomaly and data quality](outputs/charts/03_deposit_type_anomaly_and_data_quality.svg)

![Overbooking policy sensitivity](outputs/charts/04_overbooking_policy_sensitivity_heatmap.svg)

## Scenario disclosure

Core booking records are real public data. The overbooking and confirmation results are scenario simulations.

- Capacity proxy: maximum realized occupied rooms on any stay night from 2015-07-01 to 2017-08-31. City Hotel **226**, Resort Hotel **187**. This is not published inventory.
- Overbooking is applied only when realized occupancy is at least 95% of that proxy.
- Incremental demand is assumed available to fill the buffer. Denied demand is not in the data.
- Walk / relocation cost is a multiplier of stay-night ADR: 0.5x, 1.0x, 1.5x, 2.0x and 3.0x.
- Confirmation scenarios use early-release rates, resale rates and a contact cost of **1.50** per booking contacted.

Currency is the unit recorded in `adr`. The CSV does not state a currency code.

## Project structure

```text
hotel-cancellation-revenue-ops/
  data/                     raw CSV is downloaded here and gitignored
  scripts/fetch_data.py     downloads and verifies the public extract
  sql/                      data-quality, KPI and policy queries
  src/run_analysis.py       SQLite load, SQL execution, simulation, charts
  outputs/tables/           CSV and JSON results
  outputs/charts/           PNG and SVG charts
  docs/                     KPI tree, process maps, automation spec, BI spec, decision memo
```

## How to reproduce

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python scripts/fetch_data.py
python src/run_analysis.py
```

The raw file is about 16 MB, so it is gitignored. Tables and charts are committed so the results can be reviewed without downloading the extract.

## Data source and citation

Antonio, N., Almeida, A. and Nunes, L. (2019). Hotel booking demand datasets. *Data in Brief*, 22, 41-49.

Downloaded from the TidyTuesday public mirror:

https://raw.githubusercontent.com/rfordatascience/tidytuesday/master/data/2020/2020-02-11/hotels.csv

The article is published by Elsevier in *Data in Brief*. Reuse follows the source article's license terms; this repository cites the source and does not relicense the raw extract.

## BA artifacts

- [KPI tree and data dictionary](docs/01_kpi_tree_and_data_dictionary.md)
- [As-Is and To-Be process maps](docs/02_bpmn_as_is_to_be_workflow.md)
- [Power Automate workflow specification](docs/03_power_automate_workflow_spec.md)
- [BI dashboard specification](docs/04_bi_dashboard_spec.md)
- [Stakeholder decision memo](docs/05_stakeholder_decision_memo.md)
