-- 01_data_quality_audit.sql
-- Data-quality audit for the Hotel Booking Demand extract.
-- Each statement is labelled with "-- name:" so the pipeline can export it.

-- name: dq_overview
SELECT
    COUNT(*) AS bookings,
    SUM(is_canceled) AS canceled_bookings,
    ROUND(100.0 * AVG(is_canceled), 2) AS cancellation_rate_pct,
    MIN(arrival_date_year) AS first_arrival_year,
    MAX(arrival_date_year) AS last_arrival_year
FROM bookings;

-- name: dq_missing_values
SELECT 'agent' AS column_name,
       SUM(CASE WHEN agent IS NULL THEN 1 ELSE 0 END) AS null_rows,
       ROUND(100.0 * SUM(CASE WHEN agent IS NULL THEN 1 ELSE 0 END) / COUNT(*), 2) AS null_pct
FROM bookings
UNION ALL
SELECT 'company',
       SUM(CASE WHEN company IS NULL THEN 1 ELSE 0 END),
       ROUND(100.0 * SUM(CASE WHEN company IS NULL THEN 1 ELSE 0 END) / COUNT(*), 2)
FROM bookings
UNION ALL
SELECT 'country',
       SUM(CASE WHEN country IS NULL THEN 1 ELSE 0 END),
       ROUND(100.0 * SUM(CASE WHEN country IS NULL THEN 1 ELSE 0 END) / COUNT(*), 2)
FROM bookings
UNION ALL
SELECT 'children',
       SUM(CASE WHEN children IS NULL THEN 1 ELSE 0 END),
       ROUND(100.0 * SUM(CASE WHEN children IS NULL THEN 1 ELSE 0 END) / COUNT(*), 2)
FROM bookings;

-- name: dq_zero_guest_bookings
-- A booking with no adults, children or babies cannot represent a real stay.
SELECT
    COUNT(*) AS zero_guest_bookings,
    SUM(is_canceled) AS zero_guest_canceled,
    ROUND(100.0 * AVG(is_canceled), 2) AS cancellation_rate_pct,
    ROUND(SUM(adr * (stays_in_weekend_nights + stays_in_week_nights)), 2) AS listed_revenue
FROM bookings
WHERE COALESCE(adults, 0) + COALESCE(children, 0) + COALESCE(babies, 0) = 0;

-- name: dq_adr_outliers
SELECT
    SUM(CASE WHEN adr < 0 THEN 1 ELSE 0 END) AS negative_adr_bookings,
    SUM(CASE WHEN adr = 0 THEN 1 ELSE 0 END) AS zero_adr_bookings,
    SUM(CASE WHEN adr > 1000 THEN 1 ELSE 0 END) AS extreme_adr_bookings,
    ROUND(MIN(adr), 2) AS min_adr,
    ROUND(MAX(adr), 2) AS max_adr,
    ROUND(AVG(adr), 2) AS mean_adr
FROM bookings;

-- name: dq_adr_outlier_rows
SELECT hotel, is_canceled, adr, adults, market_segment,
       stays_in_weekend_nights + stays_in_week_nights AS nights
FROM bookings
WHERE adr < 0 OR adr > 1000
ORDER BY adr;

-- name: dq_zero_night_bookings
SELECT
    COUNT(*) AS zero_night_bookings,
    SUM(is_canceled) AS canceled,
    ROUND(AVG(adr), 2) AS mean_adr
FROM bookings
WHERE stays_in_weekend_nights + stays_in_week_nights = 0;

-- name: dq_duplicate_like_records
-- No booking identifier is published, so identical rows may be legitimate
-- group or allotment bookings. They are counted, not deleted.
WITH grouped AS (
    SELECT COUNT(*) AS copies
    FROM bookings
    GROUP BY
        hotel, is_canceled, lead_time, arrival_date_year, arrival_date_month,
        arrival_date_week_number, arrival_date_day_of_month,
        stays_in_weekend_nights, stays_in_week_nights, adults, children, babies,
        meal, country, market_segment, distribution_channel, is_repeated_guest,
        previous_cancellations, previous_bookings_not_canceled,
        reserved_room_type, assigned_room_type, booking_changes, deposit_type,
        agent, company, days_in_waiting_list, customer_type, adr,
        required_car_parking_spaces, total_of_special_requests,
        reservation_status, reservation_status_date
)
SELECT
    SUM(CASE WHEN copies > 1 THEN copies ELSE 0 END) AS rows_in_duplicate_groups,
    SUM(CASE WHEN copies > 1 THEN copies - 1 ELSE 0 END) AS extra_duplicate_rows,
    SUM(CASE WHEN copies > 1 THEN 1 ELSE 0 END) AS duplicate_groups
FROM grouped;

-- name: dq_non_refund_deposit_anomaly
-- "Non Refund" means a deposit equal to the full stay cost. A cancellation
-- rate near 100% is inconsistent with a forfeited deposit and is flagged.
SELECT
    deposit_type,
    COUNT(*) AS bookings,
    SUM(is_canceled) AS canceled,
    ROUND(100.0 * AVG(is_canceled), 2) AS cancellation_rate_pct,
    ROUND(SUM(CASE WHEN is_canceled = 1 THEN adr * (stays_in_weekend_nights + stays_in_week_nights) ELSE 0 END), 2) AS revenue_at_risk
FROM bookings
GROUP BY deposit_type
ORDER BY bookings DESC;

-- name: dq_non_refund_by_segment
SELECT
    hotel,
    market_segment,
    distribution_channel,
    COUNT(*) AS bookings,
    SUM(is_canceled) AS canceled,
    ROUND(100.0 * AVG(is_canceled), 2) AS cancellation_rate_pct
FROM bookings
WHERE deposit_type = 'Non Refund'
GROUP BY hotel, market_segment, distribution_channel
ORDER BY bookings DESC;

-- name: dq_status_consistency
SELECT is_canceled, reservation_status, COUNT(*) AS bookings
FROM bookings
GROUP BY is_canceled, reservation_status
ORDER BY is_canceled, reservation_status;
