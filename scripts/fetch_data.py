#!/usr/bin/env python3
"""Download the Hotel Booking Demand dataset (Antonio, Almeida & Nunes, 2019).

Source mirror: TidyTuesday 2020-02-11
https://github.com/rfordatascience/tidytuesday/tree/master/data/2020/2020-02-11

The raw CSV is about 16 MB and is gitignored. Run this script before the pipeline:

    python scripts/fetch_data.py
"""
from __future__ import annotations

import hashlib
import sys
import urllib.request
from pathlib import Path

URL = "https://raw.githubusercontent.com/rfordatascience/tidytuesday/master/data/2020/2020-02-11/hotels.csv"
DEST = Path(__file__).resolve().parent.parent / "data" / "hotels.csv"
EXPECTED_ROWS = 119390
REQUIRED = {
    "hotel", "is_canceled", "lead_time", "adr", "deposit_type",
    "market_segment", "distribution_channel", "reservation_status",
    "reservation_status_date",
}


def main() -> int:
    DEST.parent.mkdir(parents=True, exist_ok=True)
    if DEST.exists() and DEST.stat().st_size > 1_000_000:
        print(f"Already present: {DEST}")
    else:
        print(f"Downloading {URL}")
        urllib.request.urlretrieve(URL, DEST)
    digest = hashlib.sha256(DEST.read_bytes()).hexdigest()
    with DEST.open(encoding="utf-8") as fh:
        header = fh.readline().strip().split(",")
        rows = sum(1 for _ in fh)
    missing = sorted(REQUIRED - set(header))
    print(f"rows={rows} columns={len(header)} sha256={digest}")
    if rows != EXPECTED_ROWS or missing:
        print(f"Unexpected file. missing_columns={missing}", file=sys.stderr)
        return 1
    print("Verified: 119,390 bookings and required columns present.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
