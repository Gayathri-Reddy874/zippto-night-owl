-- Q1
SELECT count(*) AS delivered_orders FROM orders;
-- Q2
SELECT city, round(sum(gmv-refund),2) AS net_gmv FROM orders WHERE since_launch GROUP BY city ORDER BY net_gmv DESC;
-- Q3
SELECT round(100*avg(is_night::INT),2) AS night_share_pct FROM orders WHERE since_launch;
-- Q4
SELECT is_night, round(avg(gmv),2) AS aov FROM orders WHERE since_launch GROUP BY 1 ORDER BY 1 DESC;
-- Q5
SELECT is_night, round(100*avg(on_time::INT),2) AS on_time_pct FROM orders WHERE since_launch GROUP BY 1 ORDER BY 1 DESC;
-- Q6: night store cost = 2300 x every night-enabled store x every night since launch (empty store-nights included)
WITH store_cost AS (SELECT 2300.0 * (SELECT count(*) FROM stores WHERE night_enabled)
  * (SELECT count(DISTINCT ts_ist::DATE) FROM orders WHERE since_launch) AS total)
SELECT is_night, round((sum(net_rev-rider_cost-packaging) - CASE WHEN is_night THEN (SELECT total FROM store_cost) ELSE 0 END)/count(*),2) AS cm_per_order
FROM orders WHERE since_launch GROUP BY is_night ORDER BY 1 DESC;
-- Q7
WITH n AS (SELECT city, count(*) AS orders, sum(net_rev-rider_cost-packaging) AS contrib FROM orders WHERE since_launch AND is_night GROUP BY city),
s AS (SELECT city, 2300.0*count(*)*(SELECT count(DISTINCT ts_ist::DATE) FROM orders WHERE since_launch) AS store_cost FROM stores WHERE night_enabled GROUP BY city)
SELECT city, round((contrib-store_cost)/orders,2) AS night_cm_per_order FROM n JOIN s USING(city) ORDER BY 2;
-- Q8
SELECT round(100*avg((n>=2)::INT),2) AS night_repeat_pct FROM (SELECT customer_id, count(*) n FROM orders WHERE since_launch AND is_night GROUP BY 1);
-- Q9
SELECT is_night, round(100*sum(refund)/sum(gmv),3) AS refund_rate_pct FROM orders WHERE since_launch GROUP BY 1 ORDER BY 1 DESC;
-- Q10
SELECT (SELECT count(*) FROM raw) - (SELECT count(*) FROM dedup) AS duplicate_rows_removed;
-- Q11
SELECT count(*) AS utc_rows FROM raw WHERE source_system='legacy_pos';
-- Q12
SELECT e.experiment_group, count(DISTINCT e.customer_id) AS assigned, count(o.order_id) AS night_orders,
  round(count(o.order_id)::DOUBLE/count(DISTINCT e.customer_id),4) AS night_orders_per_user
FROM exp e LEFT JOIN orders o ON o.customer_id=e.customer_id AND o.is_night AND o.since_launch GROUP BY 1 ORDER BY 1;
