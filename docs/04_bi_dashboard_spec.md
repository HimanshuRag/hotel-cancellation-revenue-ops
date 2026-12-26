# BI dashboard specification

Audience: Revenue Operations and the General Managers of the City Hotel and the Resort Hotel.

## Power BI DAX measures

```dax
Bookings = COUNTROWS ( CleanedBookings )

Canceled Bookings =
CALCULATE ( [Bookings], CleanedBookings[is_canceled] = 1 )

Cancellation Rate =
DIVIDE ( [Canceled Bookings], [Bookings] )

Booking Revenue =
SUMX (
    CleanedBookings,
    CleanedBookings[adr]
        * ( CleanedBookings[stays_in_weekend_nights] + CleanedBookings[stays_in_week_nights] )
)

Revenue at Risk =
CALCULATE ( [Booking Revenue], CleanedBookings[is_canceled] = 1 )

Realized Revenue =
CALCULATE ( [Booking Revenue], CleanedBookings[is_canceled] = 0 )

Realized Room Nights =
CALCULATE (
    SUMX (
        CleanedBookings,
        CleanedBookings[stays_in_weekend_nights] + CleanedBookings[stays_in_week_nights]
    ),
    CleanedBookings[is_canceled] = 0
)

Net Realized ADR = DIVIDE ( [Realized Revenue], [Realized Room Nights] )

Proxy RevPAR =
DIVIDE ( [Realized Revenue in Window], [Capacity Proxy Rooms] * [Window Stay Nights] )

Walk Rate =
DIVIDE ( SUM ( OverbookingScenario[walk_room_nights] ), SUM ( OverbookingScenario[extra_bookings_accepted] ) )

Net Protected Revenue =
SUM ( OverbookingScenario[net_protected_revenue] )
```

`Proxy RevPAR` must be labelled as a proxy because room inventory is not in the source file.

## Tableau calculated fields

```text
// Cancellation Rate
SUM([is_canceled]) / COUNT([is_canceled])

// Booking Revenue
[adr] * ([stays_in_weekend_nights] + [stays_in_week_nights])

// Revenue at Risk
SUM(IF [is_canceled] = 1 THEN [adr] * ([stays_in_weekend_nights] + [stays_in_week_nights]) END)

// Net Realized ADR
SUM(IF [is_canceled] = 0 THEN [adr] * ([stays_in_weekend_nights] + [stays_in_week_nights]) END)
/
SUM(IF [is_canceled] = 0 THEN [stays_in_weekend_nights] + [stays_in_week_nights] END)

// Lead Time Bucket
IF [lead_time] <= 7 THEN "0-7"
ELSEIF [lead_time] <= 30 THEN "8-30"
ELSEIF [lead_time] <= 90 THEN "31-90"
ELSEIF [lead_time] <= 180 THEN "91-180"
ELSEIF [lead_time] <= 365 THEN "181-365"
ELSE "366+"
END

// High Risk Cohort
IF [lead_time] > 90
   AND [deposit_type] = "No Deposit"
   AND [is_repeated_guest] = 0
   AND [booking_changes] = 0
   AND [total_of_special_requests] = 0
THEN "High-risk cohort"
ELSE "All other cleaned bookings"
END
```

## Three-page wireframe

### Page 1 — Executive revenue operations

- Filters: hotel, arrival month, market segment, deposit type
- KPI cards: bookings, cancellation rate, revenue at risk, realized revenue, net realized ADR, proxy RevPAR
- Bar: revenue at risk by market segment
- Line: cancellation rate by lead-time bucket, City vs Resort
- Note: gross vs cleaned toggle

### Page 2 — Policy signals and data quality

- Repeat vs new guest cancellation rate
- Deposit type vs cancellation rate, with a warning banner on Non Refund
- Booking-change and special-request bands
- Data-quality tiles: zero-guest bookings, ADR outliers, missing company/agent/country, duplicate-like rows
- Drill-through to the Non Refund segment table

### Page 3 — Scenario lab for General Managers

- Heatmap: overbooking buffer share vs walk-cost multiplier, coloured by net protected revenue
- Table: pre-arrival confirmation sensitivity by horizon, early-release rate and resale rate
- Slicers for scenario parameters only
- Footer: scenario parameters are assumptions, not observed walk costs or observed denied demand

## Refresh and ownership

| Item | Owner |
|---|---|
| PMS extract | Reservations systems |
| Cleaning rules | Business analyst with Finance sign-off |
| Scenario parameters | Revenue operations |
| Deposit exception list | Finance |
