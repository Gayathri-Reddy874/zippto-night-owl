CREATE TABLE raw AS SELECT * FROM read_csv('data/raw/orders.csv', types={'created_at':'VARCHAR'});
CREATE TABLE stores AS SELECT * FROM read_csv('data/raw/stores.csv');
CREATE TABLE exp AS SELECT * FROM read_csv('data/raw/experiment_assignment.csv');
CREATE TABLE rider AS SELECT * FROM read_csv('data/raw/cost_rider_by_hour.csv');

-- fix city spellings and convert legacy_pos (UTC, ...Z) to IST (+05:30)
CREATE TABLE std AS SELECT * EXCLUDE (city, created_at),
  CASE lower(trim(city)) WHEN 'bombay' THEN 'Mumbai' WHEN 'mumbai' THEN 'Mumbai'
    WHEN 'blr' THEN 'Bengaluru' WHEN 'bangalore' THEN 'Bengaluru' WHEN 'bengaluru' THEN 'Bengaluru'
    WHEN 'gurgaon' THEN 'Gurugram' WHEN 'gurugram' THEN 'Gurugram'
    WHEN 'hyd' THEN 'Hyderabad' WHEN 'hyderabad' THEN 'Hyderabad' END AS city,
  CASE WHEN source_system='legacy_pos'
    THEN replace(replace(created_at::VARCHAR,'T',' '),'Z','')::TIMESTAMP + INTERVAL '330 minutes'
    ELSE replace(replace(created_at::VARCHAR,'T',' '),'Z','')::TIMESTAMP END AS ts_ist
FROM raw;

-- one row per (order_id, status): refunds share the order_id, so status must be in the key
CREATE TABLE dedup AS SELECT * FROM std
QUALIFY row_number() OVER (PARTITION BY order_id, status ORDER BY source_system)=1;
CREATE TABLE clean AS SELECT * FROM dedup WHERE NOT is_test;
CREATE TABLE refunds AS SELECT regexp_replace(order_id,'-R$','') AS order_id, -sum(gmv) AS refund FROM clean WHERE status='REFUNDED' GROUP BY 1;

-- one row per delivered order; refunds are attributed to the original order's time
CREATE TABLE orders AS SELECT c.order_id, c.customer_id, c.store_id, c.city, c.ts_ist,
  hour(c.ts_ist) AS hr, hour(c.ts_ist)<4 AS is_night, c.ts_ist>=TIMESTAMP '2026-09-28' AS since_launch,
  date_trunc('week',c.ts_ist)::DATE AS week, c.gmv, c.discount, c.delivery_fee, c.promo_code,
  c.delivered_minutes<=c.promised_minutes AS on_time, coalesce(r.refund,0) AS refund,
  e.experiment_group AS grp,
  0.22*(c.gmv-c.discount)+c.delivery_fee AS net_rev, k.rider_cost_per_order AS rider_cost, 7.0 AS packaging
FROM clean c LEFT JOIN refunds r USING(order_id) LEFT JOIN exp e USING(customer_id)
JOIN rider k ON k.hour=hour(c.ts_ist) WHERE c.status='DELIVERED';