-- 02_cancellation_kpi_analysis.sql
-- Cancellation and revenue-at-risk KPIs on the cleaned booking set.
-- Cleaned = exclude zero-guest bookings and ADR < 0 or ADR > 1000.
-- Revenue = adr * (weekend nights + week nights).
-- Revenue at risk = revenue of bookings with is_canceled = 1 (Canceled or No-Show).

-- name: kpi_gross_vs_clean
WITH flagged AS (
    SELECT *,
           CASE WHEN COALESCE(adults, 0) + COALESCE(children, 0) + COALESCE(babies, 0) = 0 THEN 1 ELSE 0 END AS zero_guest,
           CASE WHEN adr < 0 OR adr > 1000 THEN 1 ELSE 0 END AS adr_outlier,
           adr * (stays_in_weekend_nights + stays_in_week_nights) AS booking_revenue
    FROM bookings
)
SELECT 'gross' AS scope,
       COUNT(*) AS bookings,
       SUM(is_canceled) AS canceled_bookings,
       ROUND(100.0 * AVG(is_canceled), 2) AS cancellation_rate_pct,
       ROUND(SUM(booking_revenue), 2) AS booked_revenue,
       ROUND(SUM(CASE WHEN is_canceled = 1 THEN booking_revenue ELSE 0 END), 2) AS revenue_at_risk,
       ROUND(SUM(CASE WHEN is_canceled = 0 THEN booking_revenue ELSE 0 END), 2) AS realized_revenue
FROM flagged
UNION ALL
SELECT 'cleaned',
       COUNT(*),
       SUM(is_canceled),
       ROUND(100.0 * AVG(is_canceled), 2),
       ROUND(SUM(booking_revenue), 2),
       ROUND(SUM(CASE WHEN is_canceled = 1 THEN booking_revenue ELSE 0 END), 2),
       ROUND(SUM(CASE WHEN is_canceled = 0 THEN booking_revenue ELSE 0 END), 2)
FROM flagged
WHERE zero_guest = 0 AND adr_outlier = 0;

-- name: kpi_by_property
SELECT
    hotel,
    COUNT(*) AS bookings,
    SUM(is_canceled) AS canceled_bookings,
    ROUND(100.0 * AVG(is_canceled), 2) AS cancellation_rate_pct,
    ROUND(SUM(CASE WHEN is_canceled = 1 THEN adr * (stays_in_weekend_nights + stays_in_week_nights) ELSE 0 END), 2) AS revenue_at_risk,
    ROUND(SUM(CASE WHEN is_canceled = 0 THEN adr * (stays_in_weekend_nights + stays_in_week_nights) ELSE 0 END), 2) AS realized_revenue,
    ROUND(SUM(CASE WHEN is_canceled = 0 THEN adr * (stays_in_weekend_nights + stays_in_week_nights) ELSE 0 END)
          / NULLIF(SUM(CASE WHEN is_canceled = 0 THEN stays_in_weekend_nights + stays_in_week_nights ELSE 0 END), 0), 2) AS net_realized_adr
FROM cleaned_bookings
GROUP BY hotel
ORDER BY revenue_at_risk DESC;

-- name: kpi_by_market_segment
SELECT
    market_segment,
    COUNT(*) AS bookings,
    SUM(is_canceled) AS canceled_bookings,
    ROUND(100.0 * AVG(is_canceled), 2) AS cancellation_rate_pct,
    ROUND(SUM(CASE WHEN is_canceled = 1 THEN adr * (stays_in_weekend_nights + stays_in_week_nights) ELSE 0 END), 2) AS revenue_at_risk,
    ROUND(100.0 * SUM(CASE WHEN is_canceled = 1 THEN adr * (stays_in_weekend_nights + stays_in_week_nights) ELSE 0 END)
          / SUM(SUM(CASE WHEN is_canceled = 1 THEN adr * (stays_in_weekend_nights + stays_in_week_nights) ELSE 0 END)) OVER (), 2) AS share_of_revenue_at_risk_pct
FROM cleaned_bookings
GROUP BY market_segment
ORDER BY revenue_at_risk DESC;

-- name: kpi_by_distribution_channel
SELECT
    distribution_channel,
    COUNT(*) AS bookings,
    SUM(is_canceled) AS canceled_bookings,
    ROUND(100.0 * AVG(is_canceled), 2) AS cancellation_rate_pct,
    ROUND(SUM(CASE WHEN is_canceled = 1 THEN adr * (stays_in_weekend_nights + stays_in_week_nights) ELSE 0 END), 2) AS revenue_at_risk
FROM cleaned_bookings
GROUP BY distribution_channel
ORDER BY revenue_at_risk DESC;

-- name: kpi_by_lead_time_bucket
SELECT
    CASE
        WHEN lead_time <= 7 THEN '0-7'
        WHEN lead_time <= 30 THEN '8-30'
        WHEN lead_time <= 90 THEN '31-90'
        WHEN lead_time <= 180 THEN '91-180'
        WHEN lead_time <= 365 THEN '181-365'
        ELSE '366+'
    END AS lead_time_bucket,
    CASE
        WHEN lead_time <= 7 THEN 1
        WHEN lead_time <= 30 THEN 2
        WHEN lead_time <= 90 THEN 3
        WHEN lead_time <= 180 THEN 4
        WHEN lead_time <= 365 THEN 5
        ELSE 6
    END AS bucket_order,
    hotel,
    COUNT(*) AS bookings,
    SUM(is_canceled) AS canceled_bookings,
    ROUND(100.0 * AVG(is_canceled), 2) AS cancellation_rate_pct,
    ROUND(SUM(CASE WHEN is_canceled = 1 THEN adr * (stays_in_weekend_nights + stays_in_week_nights) ELSE 0 END), 2) AS revenue_at_risk
FROM cleaned_bookings
GROUP BY 1, 2, hotel
ORDER BY bucket_order, hotel;

-- name: kpi_by_customer_type
SELECT
    customer_type,
    COUNT(*) AS bookings,
    SUM(is_canceled) AS canceled_bookings,
    ROUND(100.0 * AVG(is_canceled), 2) AS cancellation_rate_pct,
    ROUND(SUM(CASE WHEN is_canceled = 1 THEN adr * (stays_in_weekend_nights + stays_in_week_nights) ELSE 0 END), 2) AS revenue_at_risk
FROM cleaned_bookings
GROUP BY customer_type
ORDER BY cancellation_rate_pct DESC;

-- name: kpi_monthly_seasonality
SELECT
    arrival_date_year,
    arrival_date_month,
    CASE arrival_date_month
        WHEN 'January' THEN 1 WHEN 'February' THEN 2 WHEN 'March' THEN 3
        WHEN 'April' THEN 4 WHEN 'May' THEN 5 WHEN 'June' THEN 6
        WHEN 'July' THEN 7 WHEN 'August' THEN 8 WHEN 'September' THEN 9
        WHEN 'October' THEN 10 WHEN 'November' THEN 11 WHEN 'December' THEN 12
    END AS month_number,
    hotel,
    COUNT(*) AS bookings,
    SUM(is_canceled) AS canceled_bookings,
    ROUND(100.0 * AVG(is_canceled), 2) AS cancellation_rate_pct,
    ROUND(SUM(CASE WHEN is_canceled = 1 THEN adr * (stays_in_weekend_nights + stays_in_week_nights) ELSE 0 END), 2) AS revenue_at_risk
FROM cleaned_bookings
GROUP BY arrival_date_year, arrival_date_month, hotel
ORDER BY arrival_date_year, month_number, hotel;

-- name: kpi_calendar_month_seasonality
SELECT
    CASE arrival_date_month
        WHEN 'January' THEN 1 WHEN 'February' THEN 2 WHEN 'March' THEN 3
        WHEN 'April' THEN 4 WHEN 'May' THEN 5 WHEN 'June' THEN 6
        WHEN 'July' THEN 7 WHEN 'August' THEN 8 WHEN 'September' THEN 9
        WHEN 'October' THEN 10 WHEN 'November' THEN 11 WHEN 'December' THEN 12
    END AS month_number,
    arrival_date_month,
    COUNT(*) AS bookings,
    ROUND(100.0 * AVG(is_canceled), 2) AS cancellation_rate_pct,
    ROUND(SUM(CASE WHEN is_canceled = 1 THEN adr * (stays_in_weekend_nights + stays_in_week_nights) ELSE 0 END), 2) AS revenue_at_risk
FROM cleaned_bookings
GROUP BY 1, 2
ORDER BY 1;
