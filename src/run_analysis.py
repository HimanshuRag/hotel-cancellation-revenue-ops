#!/usr/bin/env python3
"""Hotel cancellation and revenue-operations pipeline.

Loads the raw Hotel Booking Demand CSV into SQLite, runs the SQL audits and KPI
queries, compares gross vs cleaned metrics, runs an overbooking-buffer and
pre-arrival confirmation sensitivity model, and writes tables, charts and
pipeline_summary.json.

    python scripts/fetch_data.py
    python src/run_analysis.py
"""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import TwoSlopeNorm

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "hotels.csv"
DB = ROOT / "data" / "hotel_bookings.sqlite"
SQL_DIR = ROOT / "sql"
TABLES = ROOT / "outputs" / "tables"
CHARTS = ROOT / "outputs" / "charts"

MONTHS = {
    "January": 1, "February": 2, "March": 3, "April": 4, "May": 5, "June": 6,
    "July": 7, "August": 8, "September": 9, "October": 10, "November": 11, "December": 12,
}

# Scenario parameters. These are assumptions, not observed costs.
BUFFER_SHARES = [0.0, 0.25, 0.50, 0.75, 1.00, 1.25, 1.50]
WALK_MULTIPLIERS = [0.5, 1.0, 1.5, 2.0, 3.0]
CONSTRAINED_OCCUPANCY = 0.95
HORIZON_DAYS = 7
CONFIRM_EARLY_RELEASE = [0.10, 0.25, 0.40, 0.60]
CONFIRM_RESALE = [0.25, 0.50, 0.75]
CONTACT_COST = 1.50  # scenario currency units per booking contacted


def split_named_statements(sql_text: str) -> list[tuple[str, str]]:
    statements: list[tuple[str, str]] = []
    name = None
    buf: list[str] = []
    for line in sql_text.splitlines():
        stripped = line.strip()
        if stripped.lower().startswith("-- name:"):
            name = stripped.split(":", 1)[1].strip()
            buf = []
            continue
        buf.append(line)
        if stripped.endswith(";"):
            stmt = "\n".join(buf).strip()
            if stmt and name:
                statements.append((name, stmt))
            buf = []
            name = None
    return statements


def load_sqlite() -> sqlite3.Connection:
    if not RAW.exists():
        raise SystemExit("Missing data/hotels.csv. Run: python scripts/fetch_data.py")
    if DB.exists():
        DB.unlink()
    df = pd.read_csv(RAW)
    if len(df) != 119390:
        raise SystemExit(f"Unexpected row count: {len(df)}")
    con = sqlite3.connect(DB)
    df.to_sql("bookings", con, index=False)
    con.execute(
        """
        CREATE VIEW cleaned_bookings AS
        SELECT *
        FROM bookings
        WHERE COALESCE(adults, 0) + COALESCE(children, 0) + COALESCE(babies, 0) > 0
          AND adr >= 0
          AND adr <= 1000
        """
    )
    con.commit()
    return con


def run_sql(con: sqlite3.Connection) -> dict[str, pd.DataFrame]:
    frames: dict[str, pd.DataFrame] = {}
    for path in sorted(SQL_DIR.glob("0*.sql")):
        for name, stmt in split_named_statements(path.read_text(encoding="utf-8")):
            frame = pd.read_sql_query(stmt, con)
            frame.to_csv(TABLES / f"{name}.csv", index=False)
            frames[name] = frame
            print(f"{path.name} :: {name}: {len(frame)} rows")
    return frames


def prepare_bookings(con: sqlite3.Connection) -> pd.DataFrame:
    df = pd.read_sql_query("SELECT * FROM cleaned_bookings", con)
    df["children"] = df["children"].fillna(0)
    df["nights"] = (df["stays_in_weekend_nights"] + df["stays_in_week_nights"]).astype(int)
    df["booking_revenue"] = df["adr"] * df["nights"]
    df["arrival"] = pd.to_datetime(
        {
            "year": df["arrival_date_year"],
            "month": df["arrival_date_month"].map(MONTHS),
            "day": df["arrival_date_day_of_month"],
        }
    )
    df["status_date"] = pd.to_datetime(df["reservation_status_date"])
    df["booked"] = df["arrival"] - pd.to_timedelta(df["lead_time"], unit="D")
    return df


def night_panel(df: pd.DataFrame, horizon: int) -> tuple[pd.DataFrame, dict]:
    """Reconstruct stay-night occupancy and on-the-books position at T-horizon."""
    start = pd.Timestamp("2015-07-01")
    end = pd.Timestamp("2017-08-31")
    nights = pd.date_range(start, end)
    panels = []
    meta = {}
    stay = df[df["nights"] > 0]
    for hotel, g in stay.groupby("hotel"):
        stayed = pd.Series(0, index=nights, dtype=int)
        otb = pd.Series(0, index=nights, dtype=int)
        later_cancel = pd.Series(0, index=nights, dtype=int)
        adr_sum = pd.Series(0.0, index=nights)
        adr_n = pd.Series(0, index=nights, dtype=int)
        for row in g.itertuples(index=False):
            for k in range(int(row.nights)):
                d = row.arrival + pd.Timedelta(days=k)
                if d < start or d > end:
                    continue
                t = d - pd.Timedelta(days=horizon)
                if row.booked <= t and (row.is_canceled == 0 or row.status_date > t):
                    otb[d] += 1
                    if row.is_canceled == 1:
                        later_cancel[d] += 1
                if row.is_canceled == 0:
                    stayed[d] += 1
                    adr_sum[d] += row.adr
                    adr_n[d] += 1
        cap = int(stayed.max())
        panel = pd.DataFrame(
            {
                "hotel": hotel,
                "stay_night": nights,
                "otb": otb.to_numpy(),
                "stayed": stayed.to_numpy(),
                "later_cancel": later_cancel.to_numpy(),
                "realized_adr": (adr_sum / adr_n.replace(0, np.nan)).to_numpy(),
                "capacity_proxy": cap,
            }
        )
        panel["realized_adr"] = panel["realized_adr"].fillna(0.0)
        panel["occupancy_vs_proxy"] = panel["stayed"] / cap
        panels.append(panel)
        meta[hotel] = {
            "capacity_proxy_rooms": cap,
            "stay_nights": int(len(panel)),
            "post_horizon_cancel_rate_room_nights": float(later_cancel.sum() / otb.sum()),
            "mean_realized_occupancy_rooms": float(stayed.mean()),
        }
    return pd.concat(panels, ignore_index=True), meta


def short_lead_cancel_rate(df: pd.DataFrame) -> dict[str, float]:
    short = df[df["lead_time"] <= HORIZON_DAYS]
    return {hotel: float(g["is_canceled"].mean()) for hotel, g in short.groupby("hotel")}


def overbooking_sensitivity(panel: pd.DataFrame, meta: dict, short_rates: dict[str, float]) -> pd.DataFrame:
    rows = []
    for buffer_share in BUFFER_SHARES:
        for walk_mult in WALK_MULTIPLIERS:
            filled = walks = revenue = cost = extra_bookings = 0.0
            constrained_nights = 0
            by_hotel = {}
            for hotel, sub in panel.groupby("hotel"):
                p_late = meta[hotel]["post_horizon_cancel_rate_room_nights"]
                p_short = short_rates[hotel]
                h_filled = h_walks = h_rev = h_cost = 0.0
                for r in sub.itertuples(index=False):
                    if r.occupancy_vs_proxy < CONSTRAINED_OCCUPANCY:
                        continue
                    constrained_nights += 1
                    expected_cancel = r.otb * p_late
                    buffer_rooms = buffer_share * expected_cancel
                    extra_shows = buffer_rooms * (1.0 - p_short)
                    slack = max(r.capacity_proxy - r.stayed, 0)
                    fit = min(extra_shows, slack)
                    walk = max(extra_shows - slack, 0.0)
                    rev = fit * r.realized_adr
                    walk_cost = walk * r.realized_adr * walk_mult
                    h_filled += fit
                    h_walks += walk
                    h_rev += rev
                    h_cost += walk_cost
                    extra_bookings += buffer_rooms
                by_hotel[hotel] = {
                    "filled": h_filled,
                    "walks": h_walks,
                    "revenue": h_rev,
                    "cost": h_cost,
                    "net": h_rev - h_cost,
                }
                filled += h_filled
                walks += h_walks
                revenue += h_rev
                cost += h_cost
            rows.append(
                {
                    "buffer_share_of_expected_cancellations": buffer_share,
                    "walk_cost_multiplier": walk_mult,
                    "constrained_night_evaluations": constrained_nights,
                    "extra_bookings_accepted": round(extra_bookings, 2),
                    "room_nights_filled": round(filled, 2),
                    "walk_room_nights": round(walks, 2),
                    "revenue_protected": round(revenue, 2),
                    "walk_cost": round(cost, 2),
                    "net_protected_revenue": round(revenue - cost, 2),
                    "city_net_protected_revenue": round(by_hotel["City Hotel"]["net"], 2),
                    "resort_net_protected_revenue": round(by_hotel["Resort Hotel"]["net"], 2),
                    "walk_rate_pct": round(100.0 * walks / extra_bookings, 2) if extra_bookings else 0.0,
                }
            )
    return pd.DataFrame(rows)


def confirmation_pool(df: pd.DataFrame, horizon: int) -> dict:
    t = df["arrival"] - pd.to_timedelta(horizon, unit="D")
    active = (df["booked"] <= t) & ((df["is_canceled"] == 0) | (df["status_date"] > t))
    later = active & (df["is_canceled"] == 1)
    return {
        "horizon_days": horizon,
        "bookings_still_active": int(active.sum()),
        "later_canceled_or_no_show": int(later.sum()),
        "later_cancel_rate_pct": round(100.0 * later.sum() / active.sum(), 2),
        "later_cancel_revenue": round(float(df.loc[later, "booking_revenue"].sum()), 2),
        "later_cancel_room_nights": int(df.loc[later, "nights"].sum()),
    }


def confirmation_sensitivity(pools: dict[int, dict]) -> pd.DataFrame:
    rows = []
    for horizon, pool in pools.items():
        for release in CONFIRM_EARLY_RELEASE:
            for resale in CONFIRM_RESALE:
                recovered = pool["later_cancel_revenue"] * release * resale
                contact = pool["bookings_still_active"] * CONTACT_COST
                rows.append(
                    {
                        "confirmation_horizon_days": horizon,
                        "early_release_rate": release,
                        "resale_rate": resale,
                        "contact_cost_per_booking": CONTACT_COST,
                        "bookings_contacted": pool["bookings_still_active"],
                        "late_cancel_revenue_pool": pool["later_cancel_revenue"],
                        "revenue_recovered": round(recovered, 2),
                        "contact_cost": round(contact, 2),
                        "net_protected_revenue": round(recovered - contact, 2),
                    }
                )
    return pd.DataFrame(rows)


def style_axes(ax) -> None:
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(axis="y", color="#e6e6e6", linewidth=0.8)
    ax.set_axisbelow(True)


def save_chart(fig, stem: str) -> None:
    fig.savefig(CHARTS / f"{stem}.png", dpi=180, bbox_inches="tight", facecolor="white")
    fig.savefig(CHARTS / f"{stem}.svg", bbox_inches="tight", facecolor="white")
    plt.close(fig)


def chart_segment(seg: pd.DataFrame) -> None:
    seg = seg.sort_values("revenue_at_risk", ascending=True)
    fig, axes = plt.subplots(1, 2, figsize=(12.5, 5.6), gridspec_kw={"width_ratios": [1.05, 1]})
    colors = ["#1f4e79" if v < 40 else "#c47b2b" if v < 55 else "#a33b32" for v in seg["cancellation_rate_pct"]]
    axes[0].barh(seg["market_segment"], seg["cancellation_rate_pct"], color=colors)
    for y, v in enumerate(seg["cancellation_rate_pct"]):
        axes[0].text(v + 0.8, y, f"{v:.1f}%", va="center", fontsize=9)
    axes[0].set_xlim(0, max(seg["cancellation_rate_pct"]) * 1.18)
    axes[0].set_xlabel("Cancellation rate (%)")
    axes[0].set_title("Cancellation rate by market segment", loc="left", fontsize=12, pad=10)
    style_axes(axes[0])
    axes[0].grid(axis="y", visible=False)
    axes[0].grid(axis="x", color="#e6e6e6")

    axes[1].barh(seg["market_segment"], seg["revenue_at_risk"] / 1_000_000, color="#1f4e79")
    for y, v in enumerate(seg["revenue_at_risk"] / 1_000_000):
        axes[1].text(v + 0.08, y, f"{v:.2f}", va="center", fontsize=9)
    axes[1].set_xlim(0, (seg["revenue_at_risk"] / 1_000_000).max() * 1.18)
    axes[1].set_xlabel("Revenue at risk (millions)")
    axes[1].set_title("Revenue at risk by market segment", loc="left", fontsize=12, pad=10)
    style_axes(axes[1])
    axes[1].grid(axis="y", visible=False)
    axes[1].grid(axis="x", color="#e6e6e6")
    fig.suptitle("Cancellation and revenue at risk by market segment", fontsize=14, x=0.01, ha="left")
    fig.text(0.01, -0.02, "Cleaned bookings. Revenue at risk = ADR x booked nights on canceled and no-show bookings.", fontsize=8.5, color="#444444")
    fig.tight_layout(rect=(0, 0.02, 1, 0.94))
    save_chart(fig, "01_cancellation_and_revenue_at_risk_by_segment")


def chart_lead_time(lead: pd.DataFrame) -> None:
    order = ["0-7", "8-30", "31-90", "91-180", "181-365", "366+"]
    fig, ax = plt.subplots(figsize=(10.5, 5.8))
    palette = {"City Hotel": "#1f4e79", "Resort Hotel": "#c47b2b"}
    for hotel, g in lead.groupby("hotel"):
        g = g.set_index("lead_time_bucket").loc[order].reset_index()
        ax.plot(order, g["cancellation_rate_pct"], marker="o", linewidth=2.4, markersize=7, label=hotel, color=palette[hotel])
        for x, y in zip(order, g["cancellation_rate_pct"]):
            offset = 1.6 if hotel == "City Hotel" else -3.2
            ax.text(x, y + offset, f"{y:.1f}%", ha="center", fontsize=8.5, color=palette[hotel])
    ax.set_ylim(0, 85)
    ax.set_xlabel("Lead time (days between booking and arrival)")
    ax.set_ylabel("Cancellation rate (%)")
    ax.set_title("Cancellation rate rises with lead time, and faster at the City Hotel", loc="left", fontsize=13, pad=12)
    ax.legend(frameon=False, loc="upper left")
    style_axes(ax)
    fig.text(0.01, -0.01, "Cleaned bookings. Each point is the cancellation rate of bookings in that lead-time bucket.", fontsize=8.5, color="#444444")
    fig.tight_layout()
    save_chart(fig, "02_lead_time_cancellation_curve_city_vs_resort")


def chart_deposit(deposit: pd.DataFrame, dq_zero: pd.DataFrame, dq_adr: pd.DataFrame, dq_dup: pd.DataFrame, dq_missing: pd.DataFrame) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(12.8, 5.8), gridspec_kw={"width_ratios": [1.05, 1]})
    dep = deposit.sort_values("bookings", ascending=False)
    colors = {"No Deposit": "#1f4e79", "Non Refund": "#a33b32", "Refundable": "#5b8c5a"}
    bars = axes[0].bar(dep["deposit_type"], dep["cancellation_rate_pct"], color=[colors.get(x, "#777777") for x in dep["deposit_type"]], width=0.62)
    for bar, rate, n in zip(bars, dep["cancellation_rate_pct"], dep["bookings"]):
        axes[0].text(bar.get_x() + bar.get_width() / 2, rate + 1.8, f"{rate:.1f}%\n({n:,} bookings)", ha="center", va="bottom", fontsize=9)
    axes[0].set_ylim(0, 125)
    axes[0].set_ylabel("Cancellation rate (%)")
    axes[0].set_title("Non Refund deposits cancel at nearly 100%", loc="left", fontsize=12, pad=10)
    style_axes(axes[0])

    labels = [
        "Zero-guest bookings",
        "Negative ADR",
        "ADR above 1,000",
        "Extra duplicate-like rows",
        "Missing company",
        "Missing agent",
        "Missing country",
    ]
    values = [
        int(dq_zero["zero_guest_bookings"].iloc[0]),
        int(dq_adr["negative_adr_bookings"].iloc[0]),
        int(dq_adr["extreme_adr_bookings"].iloc[0]),
        int(dq_dup["extra_duplicate_rows"].iloc[0]),
        int(dq_missing.loc[dq_missing["column_name"] == "company", "null_rows"].iloc[0]),
        int(dq_missing.loc[dq_missing["column_name"] == "agent", "null_rows"].iloc[0]),
        int(dq_missing.loc[dq_missing["column_name"] == "country", "null_rows"].iloc[0]),
    ]
    axes[1].barh(labels[::-1], values[::-1], color="#4f6d7a")
    for y, v in enumerate(values[::-1]):
        axes[1].text(v * 1.02 + 200, y, f"{v:,}", va="center", fontsize=9)
    axes[1].set_xlim(0, max(values) * 1.22)
    axes[1].set_xlabel("Rows")
    axes[1].set_title("Data-quality flags (gross extract)", loc="left", fontsize=12, pad=10)
    style_axes(axes[1])
    axes[1].grid(axis="y", visible=False)
    axes[1].grid(axis="x", color="#e6e6e6")
    fig.suptitle("Deposit-type anomaly and data-quality audit", fontsize=14, x=0.01, ha="left")
    fig.text(
        0.01,
        -0.02,
        "Deposit rates use the gross extract. Duplicate-like rows are counted, not removed, because no booking ID is published.",
        fontsize=8.5,
        color="#444444",
    )
    fig.tight_layout(rect=(0, 0.02, 1, 0.93))
    save_chart(fig, "03_deposit_type_anomaly_and_data_quality")


def chart_heatmap(sens: pd.DataFrame) -> None:
    pivot = sens.pivot(
        index="walk_cost_multiplier",
        columns="buffer_share_of_expected_cancellations",
        values="net_protected_revenue",
    ).sort_index(ascending=False)
    values = pivot.to_numpy() / 1000.0
    fig, ax = plt.subplots(figsize=(11.2, 6.2))
    vmax = np.nanmax(np.abs(values))
    norm = TwoSlopeNorm(vmin=-vmax, vcenter=0, vmax=vmax)
    im = ax.imshow(values, cmap="RdYlGn", norm=norm, aspect="auto")
    ax.set_xticks(range(len(pivot.columns)), [f"{c:.0%}" for c in pivot.columns])
    ax.set_yticks(range(len(pivot.index)), [f"{v:.1f}x ADR" for v in pivot.index])
    ax.set_xlabel("Overbooking buffer as a share of expected cancellations after T-7")
    ax.set_ylabel("Walk / relocation cost multiplier")
    ax.set_title("Net protected revenue from an overbooking buffer (scenario)", loc="left", fontsize=13, pad=12)
    for i in range(values.shape[0]):
        for j in range(values.shape[1]):
            val = values[i, j]
            ax.text(j, i, f"{val:,.0f}", ha="center", va="center", fontsize=9, color="#1a1a1a")
    cbar = fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
    cbar.set_label("Net protected revenue (thousands)")
    fig.text(
        0.01,
        -0.03,
        "Scenario only. Applied on stay nights at or above 95% of the capacity proxy. "
        "Assumes incremental demand can fill the buffer. Cell labels are thousands of currency units.",
        fontsize=8.3,
        color="#444444",
    )
    fig.tight_layout()
    save_chart(fig, "04_overbooking_policy_sensitivity_heatmap")


def records(frame: pd.DataFrame) -> list[dict]:
    out = frame.copy()
    for col in out.columns:
        if pd.api.types.is_datetime64_any_dtype(out[col]):
            out[col] = out[col].dt.strftime("%Y-%m-%d")
    return json.loads(out.to_json(orient="records"))


def main() -> None:
    TABLES.mkdir(parents=True, exist_ok=True)
    CHARTS.mkdir(parents=True, exist_ok=True)
    con = load_sqlite()
    frames = run_sql(con)
    df = prepare_bookings(con)

    panel, meta = night_panel(df, HORIZON_DAYS)
    panel.to_csv(TABLES / "stay_night_panel.csv", index=False)
    short_rates = short_lead_cancel_rate(df)
    sens = overbooking_sensitivity(panel, meta, short_rates)
    sens.to_csv(TABLES / "overbooking_policy_sensitivity.csv", index=False)

    pools = {h: confirmation_pool(df, h) for h in (14, 7)}
    confirm = confirmation_sensitivity(pools)
    confirm.to_csv(TABLES / "pre_arrival_confirmation_sensitivity.csv", index=False)

    # Proxy RevPAR: realized room revenue / (capacity proxy x stay nights in window)
    # Proxy RevPAR uses stay nights inside 2015-07-01..2017-08-31 only,
    # so the numerator and the capacity-proxy denominator cover the same window.
    start = pd.Timestamp("2015-07-01")
    end = pd.Timestamp("2017-08-31")
    realized = df[(df["is_canceled"] == 0) & (df["nights"] > 0)]
    revpar = {}
    for hotel, g in realized.groupby("hotel"):
        revenue_in_window = 0.0
        room_nights_in_window = 0
        for row in g.itertuples(index=False):
            for k in range(int(row.nights)):
                d = row.arrival + pd.Timedelta(days=k)
                if start <= d <= end:
                    revenue_in_window += float(row.adr)
                    room_nights_in_window += 1
        booking_room_nights = int(g["nights"].sum())
        booking_revenue = float(g["booking_revenue"].sum())
        cap = meta[hotel]["capacity_proxy_rooms"]
        window_nights = meta[hotel]["stay_nights"]
        revpar[hotel] = {
            "realized_revenue_all_stays": round(booking_revenue, 2),
            "realized_room_nights_all_stays": booking_room_nights,
            "net_realized_adr": round(booking_revenue / booking_room_nights, 2) if booking_room_nights else None,
            "realized_revenue_in_window": round(revenue_in_window, 2),
            "realized_room_nights_in_window": room_nights_in_window,
            "capacity_proxy_rooms": cap,
            "window_stay_nights": window_nights,
            "available_room_nights_proxy": cap * window_nights,
            "proxy_revpar": round(revenue_in_window / (cap * window_nights), 2),
        }

    best = sens.loc[sens["net_protected_revenue"].idxmax()]
    chart_segment(frames["kpi_by_market_segment"])
    chart_lead_time(frames["kpi_by_lead_time_bucket"])
    chart_deposit(
        frames["dq_non_refund_deposit_anomaly"],
        frames["dq_zero_guest_bookings"],
        frames["dq_adr_outliers"],
        frames["dq_duplicate_like_records"],
        frames["dq_missing_values"],
    )
    chart_heatmap(sens)

    gross_clean = frames["kpi_gross_vs_clean"].set_index("scope")
    summary = {
        "dataset": {
            "name": "Hotel Booking Demand",
            "citation": "Antonio, Almeida and Nunes (2019), Hotel booking demand datasets, Data in Brief 22, 41-49",
            "mirror": "https://raw.githubusercontent.com/rfordatascience/tidytuesday/master/data/2020/2020-02-11/hotels.csv",
            "rows": int(pd.read_sql_query("SELECT COUNT(*) AS n FROM bookings", con)["n"].iloc[0]),
            "columns": int(pd.read_sql_query("SELECT * FROM bookings LIMIT 1", con).shape[1]),
        },
        "gross_vs_clean": records(frames["kpi_gross_vs_clean"]),
        "data_quality": {
            "missing": records(frames["dq_missing_values"]),
            "zero_guest": records(frames["dq_zero_guest_bookings"]),
            "adr_outliers": records(frames["dq_adr_outliers"]),
            "adr_outlier_rows": records(frames["dq_adr_outlier_rows"]),
            "zero_night": records(frames["dq_zero_night_bookings"]),
            "duplicates": records(frames["dq_duplicate_like_records"]),
            "deposit": records(frames["dq_non_refund_deposit_anomaly"]),
            "non_refund_by_segment": records(frames["dq_non_refund_by_segment"]),
        },
        "property": records(frames["kpi_by_property"]),
        "market_segment": records(frames["kpi_by_market_segment"]),
        "distribution_channel": records(frames["kpi_by_distribution_channel"]),
        "lead_time": records(frames["kpi_by_lead_time_bucket"]),
        "customer_type": records(frames["kpi_by_customer_type"]),
        "calendar_month": records(frames["kpi_calendar_month_seasonality"]),
        "repeat_vs_new": records(frames["policy_repeat_vs_new"]),
        "deposit_by_hotel": records(frames["policy_deposit_vs_cancellation"]),
        "booking_changes": records(frames["policy_booking_changes"]),
        "special_requests": records(frames["policy_special_requests"]),
        "previous_cancellations": records(frames["policy_previous_cancellations"]),
        "high_risk_cohort": records(frames["policy_high_risk_cohort"]),
        "high_risk_by_property": records(frames["policy_high_risk_by_property"]),
        "reservation_outcome": records(frames["policy_reservation_outcome"]),
        "capacity_and_horizon": meta,
        "short_lead_cancel_rate": {k: round(v, 6) for k, v in short_rates.items()},
        "revpar_proxy": revpar,
        "scenario_parameters": {
            "decision_horizon_days": HORIZON_DAYS,
            "constrained_occupancy_threshold": CONSTRAINED_OCCUPANCY,
            "buffer_shares": BUFFER_SHARES,
            "walk_cost_multipliers": WALK_MULTIPLIERS,
            "confirmation_early_release_rates": CONFIRM_EARLY_RELEASE,
            "confirmation_resale_rates": CONFIRM_RESALE,
            "contact_cost_per_booking": CONTACT_COST,
            "capacity_proxy_rule": "Maximum realized occupied rooms on any stay night from 2015-07-01 to 2017-08-31, by hotel. This is a lower-bound proxy, not published inventory.",
            "incremental_demand_assumption": "On constrained nights, incremental demand is assumed available to fill the overbooking buffer. Denied demand is not observed.",
            "extra_booking_show_rate": "Additional buffer bookings are assumed to show at 1 minus the hotel's observed cancellation rate for lead time of 7 days or less.",
        },
        "overbooking_sensitivity": records(sens),
        "best_overbooking_scenario": {k: (float(v) if isinstance(v, (np.floating, float)) else int(v) if isinstance(v, (np.integer,)) else v) for k, v in best.to_dict().items()},
        "confirmation_pools": {str(k): v for k, v in pools.items()},
        "confirmation_sensitivity": records(confirm),
        "cleaned_bookings": int(gross_clean.loc["cleaned", "bookings"]),
    }
    (TABLES / "pipeline_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    con.close()
    print("Wrote", TABLES / "pipeline_summary.json")


if __name__ == "__main__":
    main()
