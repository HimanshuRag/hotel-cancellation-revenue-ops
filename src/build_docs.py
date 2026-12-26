#!/usr/bin/env python3
"""Write README.md and docs/05_stakeholder_decision_memo.md from pipeline outputs.

Every figure inserted here is read from outputs/tables/pipeline_summary.json.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
S = json.loads((ROOT / "outputs" / "tables" / "pipeline_summary.json").read_text(encoding="utf-8"))


def n(value, digits=0) -> str:
    return f"{value:,.{digits}f}"


def pct(value, digits=2) -> str:
    return f"{value:.{digits}f}%"


def row(items, key, value):
    for item in items:
        if item.get(key) == value:
            return item
    raise KeyError(value)


gross = row(S["gross_vs_clean"], "scope", "gross")
clean = row(S["gross_vs_clean"], "scope", "cleaned")
city = row(S["property"], "hotel", "City Hotel")
resort = row(S["property"], "hotel", "Resort Hotel")
online = row(S["market_segment"], "market_segment", "Online TA")
groups = row(S["market_segment"], "market_segment", "Groups")
direct = row(S["market_segment"], "market_segment", "Direct")
tato = row(S["distribution_channel"], "distribution_channel", "TA/TO")
new = row(S["repeat_vs_new"], "guest_type", "New guest")
repeat = row(S["repeat_vs_new"], "guest_type", "Repeat guest")
high = row(S["high_risk_cohort"], "cohort", "High-risk cohort")
other = row(S["high_risk_cohort"], "cohort", "All other cleaned bookings")
prior = row(S["previous_cancellations"], "prior_cancellation_flag", "Prior cancellation")
no_prior = row(S["previous_cancellations"], "prior_cancellation_flag", "No prior cancellation")
chg0 = row(S["booking_changes"], "booking_change_band", "0 changes")
chg1 = row(S["booking_changes"], "booking_change_band", "1 change")
req0 = row(S["special_requests"], "special_request_band", "0 requests")
req1 = row(S["special_requests"], "special_request_band", "1 request")
nr = row(S["data_quality"]["deposit"], "deposit_type", "Non Refund")
nd = row(S["data_quality"]["deposit"], "deposit_type", "No Deposit")
rf = row(S["data_quality"]["deposit"], "deposit_type", "Refundable")
zero = S["data_quality"]["zero_guest"][0]
adr = S["data_quality"]["adr_outliers"][0]
dup = S["data_quality"]["duplicates"][0]
missing = {m["column_name"]: m for m in S["data_quality"]["missing"]}
lead = {(r["lead_time_bucket"], r["hotel"]): r for r in S["lead_time"]}
rp_city = S["revpar_proxy"]["City Hotel"]
rp_resort = S["revpar_proxy"]["Resort Hotel"]
pool14 = S["confirmation_pools"]["14"]
pool7 = S["confirmation_pools"]["7"]
sens = S["overbooking_sensitivity"]


def scen(buffer, walk):
    for r in sens:
        if r["buffer_share_of_expected_cancellations"] == buffer and r["walk_cost_multiplier"] == walk:
            return r
    raise KeyError((buffer, walk))


robust = scen(0.50, 1.0)
robust_high = scen(0.50, 3.0)
best = S["best_overbooking_scenario"]
conf = S["confirmation_sensitivity"]


def conf_row(h, release, resale):
    for r in conf:
        if r["confirmation_horizon_days"] == h and r["early_release_rate"] == release and r["resale_rate"] == resale:
            return r
    raise KeyError((h, release, resale))


c14 = conf_row(14, 0.25, 0.50)
c7 = conf_row(7, 0.25, 0.50)
nr_city_groups = None
for item in S["data_quality"]["non_refund_by_segment"]:
    if item["hotel"] == "City Hotel" and item["market_segment"] == "Groups" and item["distribution_channel"] == "TA/TO":
        nr_city_groups = item

readme = f"""# Hotel Cancellation and Revenue Operations

Business analyst case study on real hotel bookings: where cancellations put revenue at risk, which data-quality issues must be resolved before a policy change, and how an overbooking buffer and pre-arrival confirmation behave under explicit scenario assumptions.

## Executive summary

The extract contains **{n(gross['bookings'])}** bookings across a City Hotel and a Resort Hotel. After removing **{n(zero['zero_guest_bookings'])}** zero-guest bookings and **{n(adr['negative_adr_bookings'] + adr['extreme_adr_bookings'])}** ADR outliers, the cleaned set has **{n(clean['bookings'])}** bookings and a cancellation rate of **{pct(clean['cancellation_rate_pct'])}**. Revenue at risk on cleaned canceled and no-show bookings is **{n(clean['revenue_at_risk'], 2)}**.

The City Hotel cancels at **{pct(city['cancellation_rate_pct'])}**, against **{pct(resort['cancellation_rate_pct'])}** at the Resort Hotel. Online TA accounts for **{pct(online['share_of_revenue_at_risk_pct'])}** of cleaned revenue at risk. Non Refund deposits cancel at **{pct(nr['cancellation_rate_pct'])}**, which is not credible for a deposit equal to the full stay and should be investigated with PMS and Finance before deposit policy is changed.

A conservative overbooking buffer of **50%** of expected cancellations after T-7 produces scenario net protected revenue of **{n(robust['net_protected_revenue'], 2)}** when a walk costs **1.0x** ADR, and **{n(robust_high['net_protected_revenue'], 2)}** when a walk costs **3.0x** ADR. These scenario results are not observed savings.

## Key verified metrics

| Metric | Value |
|---|---:|
| Gross bookings | {n(gross['bookings'])} |
| Gross cancellation rate | {pct(gross['cancellation_rate_pct'])} |
| Cleaned bookings | {n(clean['bookings'])} |
| Cleaned cancellation rate | {pct(clean['cancellation_rate_pct'])} |
| Cleaned revenue at risk | {n(clean['revenue_at_risk'], 2)} |
| Cleaned realized revenue | {n(clean['realized_revenue'], 2)} |
| City Hotel cancellation rate | {pct(city['cancellation_rate_pct'])} |
| Resort Hotel cancellation rate | {pct(resort['cancellation_rate_pct'])} |
| City Hotel revenue at risk | {n(city['revenue_at_risk'], 2)} |
| Resort Hotel revenue at risk | {n(resort['revenue_at_risk'], 2)} |
| City Hotel net realized ADR | {n(city['net_realized_adr'], 2)} |
| Resort Hotel net realized ADR | {n(resort['net_realized_adr'], 2)} |
| City Hotel proxy RevPAR | {n(rp_city['proxy_revpar'], 2)} |
| Resort Hotel proxy RevPAR | {n(rp_resort['proxy_revpar'], 2)} |
| Online TA share of revenue at risk | {pct(online['share_of_revenue_at_risk_pct'])} |
| Groups cancellation rate | {pct(groups['cancellation_rate_pct'])} |
| Direct cancellation rate | {pct(direct['cancellation_rate_pct'])} |
| TA/TO channel cancellation rate | {pct(tato['cancellation_rate_pct'])} |
| New guest cancellation rate | {pct(new['cancellation_rate_pct'])} |
| Repeat guest cancellation rate | {pct(repeat['cancellation_rate_pct'])} |
| Non Refund cancellation rate (gross) | {pct(nr['cancellation_rate_pct'])} |
| Non Refund bookings (gross) | {n(nr['bookings'])} |
| High-risk cohort bookings | {n(high['bookings'])} |
| High-risk cohort cancellation rate | {pct(high['cancellation_rate_pct'])} |
| City lead time 366+ cancellation rate | {pct(lead[('366+', 'City Hotel')]['cancellation_rate_pct'])} |
| Resort lead time 366+ cancellation rate | {pct(lead[('366+', 'Resort Hotel')]['cancellation_rate_pct'])} |
| Overbooking net, 50% buffer, 1.0x walk | {n(robust['net_protected_revenue'], 2)} |
| Overbooking net, 50% buffer, 3.0x walk | {n(robust_high['net_protected_revenue'], 2)} |

All figures above are produced by `src/run_analysis.py` and stored in `outputs/tables/pipeline_summary.json`.

## Charts

![Cancellation and revenue at risk by segment](outputs/charts/01_cancellation_and_revenue_at_risk_by_segment.png)

![Lead time cancellation curve](outputs/charts/02_lead_time_cancellation_curve_city_vs_resort.png)

![Deposit anomaly and data quality](outputs/charts/03_deposit_type_anomaly_and_data_quality.png)

![Overbooking policy sensitivity](outputs/charts/04_overbooking_policy_sensitivity_heatmap.png)

## Scenario disclosure

Core booking records are real public data. The overbooking and confirmation results are scenario simulations.

- Capacity proxy: maximum realized occupied rooms on any stay night from 2015-07-01 to 2017-08-31. City Hotel **{n(rp_city['capacity_proxy_rooms'])}**, Resort Hotel **{n(rp_resort['capacity_proxy_rooms'])}**. This is not published inventory.
- Overbooking is applied only when realized occupancy is at least 95% of that proxy.
- Incremental demand is assumed available to fill the buffer. Denied demand is not in the data.
- Walk / relocation cost is a multiplier of stay-night ADR: 0.5x, 1.0x, 1.5x, 2.0x and 3.0x.
- Confirmation scenarios use early-release rates, resale rates and a contact cost of **{n(S['scenario_parameters']['contact_cost_per_booking'], 2)}** per booking contacted.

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
"""

memo = f"""# Stakeholder decision memo

**To:** Revenue Operations, City Hotel and Resort Hotel General Managers, Finance, PMS owner  
**From:** Business Analysis  
**Subject:** Cancellation revenue at risk, the Non Refund deposit anomaly, and a controlled two-property test

## Decision requested

Approve a phased test of pre-arrival confirmation and waitlist backfill, and a conservative overbooking buffer on constrained nights. Do **not** change Non Refund deposit policy until PMS and Finance explain why those bookings cancel at nearly 100%.

## Key findings

Cleaned bookings: **{n(clean['bookings'])}** of **{n(gross['bookings'])}** gross bookings. Cleaning removes **{n(zero['zero_guest_bookings'])}** zero-guest bookings, **{n(adr['negative_adr_bookings'])}** negative ADR booking and **{n(adr['extreme_adr_bookings'])}** booking with ADR above 1,000.

| Scope | Bookings | Cancellation rate | Revenue at risk | Realized revenue |
|---|---:|---:|---:|---:|
| Gross | {n(gross['bookings'])} | {pct(gross['cancellation_rate_pct'])} | {n(gross['revenue_at_risk'], 2)} | {n(gross['realized_revenue'], 2)} |
| Cleaned | {n(clean['bookings'])} | {pct(clean['cancellation_rate_pct'])} | {n(clean['revenue_at_risk'], 2)} | {n(clean['realized_revenue'], 2)} |

- City Hotel cancellation rate **{pct(city['cancellation_rate_pct'])}**, revenue at risk **{n(city['revenue_at_risk'], 2)}**.
- Resort Hotel cancellation rate **{pct(resort['cancellation_rate_pct'])}**, revenue at risk **{n(resort['revenue_at_risk'], 2)}**.
- Online TA is **{pct(online['share_of_revenue_at_risk_pct'])}** of cleaned revenue at risk ({n(online['revenue_at_risk'], 2)}).
- Groups cancel at **{pct(groups['cancellation_rate_pct'])}**. Direct bookings cancel at **{pct(direct['cancellation_rate_pct'])}**.
- Cancellation rises with lead time. At 366+ days, City Hotel is **{pct(lead[('366+', 'City Hotel')]['cancellation_rate_pct'])}** and Resort Hotel is **{pct(lead[('366+', 'Resort Hotel')]['cancellation_rate_pct'])}**.
- Repeat guests cancel at **{pct(repeat['cancellation_rate_pct'])}**, new guests at **{pct(new['cancellation_rate_pct'])}**.
- Bookings with a prior cancellation cancel at **{pct(prior['cancellation_rate_pct'])}**, against **{pct(no_prior['cancellation_rate_pct'])}** with no prior cancellation.
- One booking change: cancellation rate **{pct(chg1['cancellation_rate_pct'])}**, against **{pct(chg0['cancellation_rate_pct'])}** with no changes.
- One special request: cancellation rate **{pct(req1['cancellation_rate_pct'])}**, against **{pct(req0['cancellation_rate_pct'])}** with none.
- High-risk cohort (lead time > 90, no deposit, new guest, no changes, no special requests): **{n(high['bookings'])}** bookings, **{pct(high['share_of_bookings_pct'])}** of cleaned bookings, cancellation rate **{pct(high['cancellation_rate_pct'])}**, revenue at risk **{n(high['revenue_at_risk'], 2)}**. Other cleaned bookings cancel at **{pct(other['cancellation_rate_pct'])}**.

Proxy RevPAR, using the capacity proxy, is **{n(rp_city['proxy_revpar'], 2)}** at the City Hotel and **{n(rp_resort['proxy_revpar'], 2)}** at the Resort Hotel. Net realized ADR is **{n(city['net_realized_adr'], 2)}** and **{n(resort['net_realized_adr'], 2)}**.

## Data-quality note: Non Refund deposits

On the gross extract, Non Refund bookings number **{n(nr['bookings'])}** and cancel at **{pct(nr['cancellation_rate_pct'])}**. No Deposit bookings cancel at **{pct(nd['cancellation_rate_pct'])}**, and Refundable bookings cancel at **{pct(rf['cancellation_rate_pct'])}**.

The data dictionary defines Non Refund as a deposit equal to the total stay cost. A cancellation rate near 100% is inconsistent with a deposit that the guest would forfeit. The concentration is in group and offline agency business. City Hotel Groups via TA/TO account for **{n(nr_city_groups['bookings'])}** Non Refund bookings, with a cancellation rate of **{pct(nr_city_groups['cancellation_rate_pct'])}**.

This is a flag, not a root cause. Possible explanations to test with the PMS owner and Finance include a deposit flag written at cancellation, group blocks cancelled and rebooked, or deposits that were not collected. A BA should not recommend stricter deposit enforcement from this field until that reconciliation is done.

Other audit counts on the gross extract: missing company **{n(missing['company']['null_rows'])}** ({pct(missing['company']['null_pct'])}), missing agent **{n(missing['agent']['null_rows'])}**, missing country **{n(missing['country']['null_rows'])}**, extra duplicate-like rows **{n(dup['extra_duplicate_rows'])}**. Duplicate-like rows are not deleted because the extract has no booking identifier.

## Policy scenarios

### Overbooking buffer

The model reconstructs rooms on the books 7 days before each stay night and evaluates a buffer only on nights at or above 95% of the capacity proxy. Capacity proxy: City Hotel **{n(rp_city['capacity_proxy_rooms'])}** rooms, Resort Hotel **{n(rp_resort['capacity_proxy_rooms'])}** rooms.

| Scenario | Room nights filled | Walk room nights | Revenue protected | Walk cost | Net protected revenue |
|---|---:|---:|---:|---:|---:|
| 50% buffer, walk cost 1.0x ADR | {n(robust['room_nights_filled'], 2)} | {n(robust['walk_room_nights'], 2)} | {n(robust['revenue_protected'], 2)} | {n(robust['walk_cost'], 2)} | {n(robust['net_protected_revenue'], 2)} |
| 50% buffer, walk cost 3.0x ADR | {n(robust_high['room_nights_filled'], 2)} | {n(robust_high['walk_room_nights'], 2)} | {n(robust_high['revenue_protected'], 2)} | {n(robust_high['walk_cost'], 2)} | {n(robust_high['net_protected_revenue'], 2)} |
| Best net in the grid: {best['buffer_share_of_expected_cancellations']:.0%} buffer, walk cost {best['walk_cost_multiplier']:.1f}x ADR | {n(best['room_nights_filled'], 2)} | {n(best['walk_room_nights'], 2)} | {n(best['revenue_protected'], 2)} | {n(best['walk_cost'], 2)} | {n(best['net_protected_revenue'], 2)} |

The highest net in the grid is **{n(best['net_protected_revenue'], 2)}**, but it assumes a low walk cost and produces **{n(best['walk_room_nights'], 2)}** walk room nights, with a walk rate of **{pct(best['walk_rate_pct'])}** of extra bookings accepted. The 50% buffer remains positive at a 3.0x walk cost, so it is the more robust starting point.

### Pre-arrival confirmation

At T-14, **{n(pool14['bookings_still_active'])}** cleaned bookings are still active, and **{n(pool14['later_canceled_or_no_show'])}** of them later cancel or no-show, with listed revenue **{n(pool14['later_cancel_revenue'], 2)}**. At T-7, **{n(pool7['bookings_still_active'])}** are still active and **{n(pool7['later_canceled_or_no_show'])}** later cancel or no-show, with listed revenue **{n(pool7['later_cancel_revenue'], 2)}**.

If 25% of that later-cancel revenue is released early and 50% of the released value is resold, and each contacted booking costs **{n(S['scenario_parameters']['contact_cost_per_booking'], 2)}**:

| Horizon | Bookings contacted | Revenue recovered | Contact cost | Net protected revenue |
|---|---:|---:|---:|---:|
| T-14 | {n(c14['bookings_contacted'])} | {n(c14['revenue_recovered'], 2)} | {n(c14['contact_cost'], 2)} | {n(c14['net_protected_revenue'], 2)} |
| T-7 | {n(c7['bookings_contacted'])} | {n(c7['revenue_recovered'], 2)} | {n(c7['contact_cost'], 2)} | {n(c7['net_protected_revenue'], 2)} |

Contacting every active booking is expensive. The operating recommendation is to start with the high-risk cohort rather than the full active book.

## Recommendations

1. Ask PMS and Finance to reconcile Non Refund cancellations against deposit collection before any deposit-policy change.
2. Pilot T-14 and T-7 confirmation on the high-risk cohort, with no automatic cancellation for non-response.
3. Backfill released rooms from the waitlist and record resale success.
4. Test a 50% overbooking buffer only on nights near the capacity proxy, and track walks.
5. Keep duplicate-like rows in reporting until a booking identifier is available.

## Phased two-property rollout

| Phase | Scope | Exit criterion |
|---|---|---|
| 0. Data reconciliation | Both properties, Non Refund exception list | Finance and PMS owner classify the anomaly |
| 1. City Hotel pilot | High-risk cohort, T-14 / T-7 confirmation and waitlist backfill | Confirmation outcomes and resale are logged for a full arrival month |
| 2. Resort Hotel pilot | Same process, separate baseline because cancellation behaviour differs | Same logging standard, no uncontrolled auto-cancel |
| 3. Controlled overbooking | Constrained nights only, 50% buffer | Walks and relocation cost recorded against the scenario |
| 4. Review | Both General Managers | Decide whether to extend, narrow or stop |

## UAT acceptance criteria

1. Gross and cleaned booking counts reconcile to the audit tables.
2. Zero-guest bookings and ADR outliers are excluded from cleaned KPIs and listed in the audit.
3. Non Refund cancellations appear on the Finance exception list when no matching deposit is found.
4. A high-risk booking receives one T-14 confirmation, and a confirmed booking does not receive the T-7 reminder.
5. Non-response creates a manual task and does not cancel the booking.
6. A released room creates a waitlist offer and an audit record.
7. Overbooking is not applied on nights below 95% of the capacity proxy.
8. Dashboard scenario pages label walk-cost multipliers, resale rates and the capacity proxy as assumptions.
"""

(ROOT / "README.md").write_text(readme, encoding="utf-8")
(ROOT / "docs" / "05_stakeholder_decision_memo.md").write_text(memo, encoding="utf-8")
print("wrote README and memo")
