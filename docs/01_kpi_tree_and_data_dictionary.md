# KPI tree and data dictionary

## Business question

How much booked revenue is lost to cancellations and no-shows at the City Hotel and the Resort Hotel, which segments drive that loss, and which pre-arrival and overbooking actions are worth testing before any policy change?

## Executive KPI tree

```mermaid
flowchart TD
    A[Net realized room revenue] --> B[Realized room nights]
    A --> C[Net Realized ADR]
    D[Proxy RevPAR] --> A
    D --> E[Available room nights proxy]
    F[Cancellation Rate] --> G[Canceled bookings]
    F --> H[All bookings]
    I[Revenue at Risk] --> J[ADR x booked nights on canceled and no-show bookings]
    K[Walk Rate] --> L[Walk room nights]
    K --> M[Extra bookings accepted]
    N[Net Protected Revenue] --> O[Revenue protected by filled rooms]
    N --> P[Walk or relocation cost]
    N --> Q[Confirmation contact cost]
```

| KPI | Definition used in this project | Notes |
|---|---|---|
| Cancellation Rate | Canceled or no-show bookings / bookings | `is_canceled = 1` includes both Canceled and No-Show |
| Revenue at Risk | Sum of `adr * (stays_in_weekend_nights + stays_in_week_nights)` where `is_canceled = 1` | Listed booking value, not cash already collected |
| Net Realized ADR | Realized room revenue / realized room nights, checked-out bookings | Booking-level ADR weighted by nights |
| Proxy RevPAR | Realized room revenue on stay nights from 2015-07-01 to 2017-08-31 / (capacity proxy x stay nights in that window) | Capacity is not published. Proxy = maximum realized occupied rooms on any stay night in the window, by hotel |
| Walk Rate | Walk room nights / extra bookings accepted in the overbooking scenario | Scenario output, not an observed walk log |
| Net Protected Revenue | Revenue protected minus walk/relocation cost, and minus contact cost for the confirmation scenarios | Depends on labeled scenario parameters |

## Data dictionary

Source: Antonio, Almeida and Nunes (2019), *Hotel booking demand datasets*, Data in Brief, 22, 41–49. Public mirror: TidyTuesday 2020-02-11 `hotels.csv`.

| Column | Meaning |
|---|---|
| hotel | Resort Hotel or City Hotel |
| is_canceled | 1 if the booking was canceled or recorded as a no-show, else 0 |
| lead_time | Days between booking entry in the PMS and arrival |
| arrival_date_year / month / week_number / day_of_month | Arrival date parts |
| stays_in_weekend_nights | Saturday or Sunday nights booked |
| stays_in_week_nights | Monday to Friday nights booked |
| adults, children, babies | Guest counts |
| meal | Meal package |
| country | Country of origin |
| market_segment | Market segment, including Online TA, Offline TA/TO, Groups, Direct, Corporate |
| distribution_channel | Distribution channel |
| is_repeated_guest | 1 if the booking name was a repeated guest |
| previous_cancellations | Prior cancellations by the customer |
| previous_bookings_not_canceled | Prior bookings not canceled |
| reserved_room_type, assigned_room_type | Anonymised room codes |
| booking_changes | Amendments before check-in or cancellation |
| deposit_type | No Deposit, Non Refund, or Refundable |
| agent, company | Anonymised agency or company ID |
| days_in_waiting_list | Days on the waiting list before confirmation |
| customer_type | Contract, Group, Transient, Transient-Party |
| adr | Average daily rate |
| required_car_parking_spaces | Parking spaces requested |
| total_of_special_requests | Special requests |
| reservation_status | Canceled, Check-Out, or No-Show |
| reservation_status_date | Date the last status was set. For cancellations this is treated as the cancellation date |

## Cleaning rules

| Rule | Treatment | Reason |
|---|---|---|
| Zero-guest bookings | Excluded from cleaned KPIs | Adults + children + babies = 0 cannot be a real stay |
| Negative ADR | Excluded from cleaned KPIs | A negative rate is not a valid selling price |
| ADR above 1,000 | Excluded from cleaned KPIs | One extreme value of 5,400 sits far above the rest of the distribution |
| Missing children | Treated as 0 in the guest-count check | Only a handful of rows |
| Missing agent, company, country | Retained | Missing company is common and is not required for the cancellation KPIs |
| Exact duplicate-like rows | Counted, not removed | No booking ID is published, so identical rows can be legitimate group or allotment bookings |
| Zero-night bookings | Retained in booking KPIs; excluded from stay-night occupancy | They contribute no room night |
| Non Refund deposit anomaly | Retained and flagged | Removing it would hide a data-quality issue that Finance and the PMS owner need to explain |

Gross and cleaned totals are both exported in `outputs/tables/kpi_gross_vs_clean.csv`.

## Scenario parameters

These are not observed costs or observed denied demand:

- Overbooking buffer share of expected cancellations still to come after T-7: 0%, 25%, 50%, 75%, 100%, 125%, 150%.
- Walk / relocation cost multiplier: 0.5x, 1.0x, 1.5x, 2.0x, 3.0x the stay-night realized ADR.
- Overbooking is evaluated only on stay nights where realized occupancy is at least 95% of the capacity proxy.
- Incremental demand is assumed available to fill the buffer on those constrained nights.
- Extra buffer bookings are assumed to show at 1 minus the hotel's observed cancellation rate for lead times of 7 days or less.
- Pre-arrival confirmation: early-release rates of 10%, 25%, 40%, 60%; resale rates of 25%, 50%, 75%; contact cost of 1.50 per booking still active at the horizon.
