-- 03_policy_and_overbooking_segments.sql
-- Policy signals on the cleaned booking set: repeat guests, deposit type,
-- booking changes, special requests, prior cancellations, and high-risk cohorts.

-- name: policy_repeat_vs_new
SELECT
    CASE WHEN is_repeated_guest = 1 THEN 'Repeat guest' ELSE 'New guest' END AS guest_type,
    COUNT(*) AS bookings,
    SUM(is_canceled) AS canceled_bookings,
    ROUND(100.0 * AVG(is_canceled), 2) AS cancellation_rate_pct,
    ROUND(SUM(CASE WHEN is_canceled = 1 THEN adr * (stays_in_weekend_nights + stays_in_week_nights) ELSE 0 END), 2) AS revenue_at_risk
FROM cleaned_bookings
GROUP BY is_repeated_guest
ORDER BY is_repeated_guest;

-- name: policy_deposit_vs_cancellation
SELECT
    deposit_type,
    hotel,
    COUNT(*) AS bookings,
    SUM(is_canceled) AS canceled_bookings,
    ROUND(100.0 * AVG(is_canceled), 2) AS cancellation_rate_pct,
    ROUND(SUM(CASE WHEN is_canceled = 1 THEN adr * (stays_in_weekend_nights + stays_in_week_nights) ELSE 0 END), 2) AS revenue_at_risk,
    ROUND(SUM(CASE WHEN is_canceled = 0 THEN adr * (stays_in_weekend_nights + stays_in_week_nights) ELSE 0 END), 2) AS realized_revenue
FROM cleaned_bookings
GROUP BY deposit_type, hotel
ORDER BY deposit_type, hotel;

-- name: policy_booking_changes
SELECT
    CASE
        WHEN booking_changes = 0 THEN '0 changes'
        WHEN booking_changes = 1 THEN '1 change'
        ELSE '2+ changes'
    END AS booking_change_band,
    COUNT(*) AS bookings,
    SUM(is_canceled) AS canceled_bookings,
    ROUND(100.0 * AVG(is_canceled), 2) AS cancellation_rate_pct,
    ROUND(SUM(CASE WHEN is_canceled = 1 THEN adr * (stays_in_weekend_nights + stays_in_week_nights) ELSE 0 END), 2) AS revenue_at_risk
FROM cleaned_bookings
GROUP BY 1
ORDER BY 1;

-- name: policy_special_requests
SELECT
    CASE WHEN total_of_special_requests = 0 THEN '0 requests'
         WHEN total_of_special_requests = 1 THEN '1 request'
         ELSE '2+ requests' END AS special_request_band,
    COUNT(*) AS bookings,
    SUM(is_canceled) AS canceled_bookings,
    ROUND(100.0 * AVG(is_canceled), 2) AS cancellation_rate_pct,
    ROUND(SUM(CASE WHEN is_canceled = 1 THEN adr * (stays_in_weekend_nights + stays_in_week_nights) ELSE 0 END), 2) AS revenue_at_risk
FROM cleaned_bookings
GROUP BY 1
ORDER BY 1;

-- name: policy_previous_cancellations
SELECT
    CASE WHEN previous_cancellations = 0 THEN 'No prior cancellation' ELSE 'Prior cancellation' END AS prior_cancellation_flag,
    COUNT(*) AS bookings,
    SUM(is_canceled) AS canceled_bookings,
    ROUND(100.0 * AVG(is_canceled), 2) AS cancellation_rate_pct,
    ROUND(SUM(CASE WHEN is_canceled = 1 THEN adr * (stays_in_weekend_nights + stays_in_week_nights) ELSE 0 END), 2) AS revenue_at_risk
FROM cleaned_bookings
GROUP BY 1
ORDER BY 1;

-- name: policy_high_risk_cohort
-- High-risk cohort definition (rule, not a trained model):
-- lead time > 90 days, no deposit, new guest, no booking changes,
-- no special requests. Used to size a pre-arrival confirmation audience.
SELECT
    CASE
        WHEN lead_time > 90
         AND deposit_type = 'No Deposit'
         AND is_repeated_guest = 0
         AND booking_changes = 0
         AND total_of_special_requests = 0
        THEN 'High-risk cohort'
        ELSE 'All other cleaned bookings'
    END AS cohort,
    COUNT(*) AS bookings,
    SUM(is_canceled) AS canceled_bookings,
    ROUND(100.0 * AVG(is_canceled), 2) AS cancellation_rate_pct,
    ROUND(SUM(CASE WHEN is_canceled = 1 THEN adr * (stays_in_weekend_nights + stays_in_week_nights) ELSE 0 END), 2) AS revenue_at_risk,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS share_of_bookings_pct
FROM cleaned_bookings
GROUP BY 1
ORDER BY 1;

-- name: policy_high_risk_by_property
SELECT
    hotel,
    COUNT(*) AS bookings,
    SUM(is_canceled) AS canceled_bookings,
    ROUND(100.0 * AVG(is_canceled), 2) AS cancellation_rate_pct,
    ROUND(SUM(CASE WHEN is_canceled = 1 THEN adr * (stays_in_weekend_nights + stays_in_week_nights) ELSE 0 END), 2) AS revenue_at_risk
FROM cleaned_bookings
WHERE lead_time > 90
  AND deposit_type = 'No Deposit'
  AND is_repeated_guest = 0
  AND booking_changes = 0
  AND total_of_special_requests = 0
GROUP BY hotel
ORDER BY hotel;

-- name: policy_reservation_outcome
SELECT
    reservation_status,
    COUNT(*) AS bookings,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS share_pct,
    ROUND(SUM(adr * (stays_in_weekend_nights + stays_in_week_nights)), 2) AS booking_revenue
FROM cleaned_bookings
GROUP BY reservation_status
ORDER BY bookings DESC;
