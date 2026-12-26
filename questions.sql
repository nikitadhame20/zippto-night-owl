-- Run against the SQLite tables/views created in analysis.py.
-- Q1
SELECT COUNT(*) AS delivered_orders FROM orders;

-- Q2
SELECT city, ROUND(SUM(net_gmv),2) AS net_gmv FROM post GROUP BY city ORDER BY net_gmv DESC;

-- Q3
SELECT 100.0*SUM(band='Night')/COUNT(*) AS night_share_pct FROM post;

-- Q4
SELECT band, AVG(gmv) AS aov FROM post GROUP BY band;

-- Q5
SELECT band, 100.0*AVG(on_time) AS on_time_pct FROM post GROUP BY band;

-- Q6
SELECT band, (SUM(margin)-CASE WHEN band='Night' THEN (SELECT SUM(idle_cost) FROM store_nights) ELSE 0 END)/COUNT(*) AS margin_per_order FROM post GROUP BY band;

-- Q7
SELECT city,(SUM(margin)-(SELECT SUM(idle_cost) FROM store_nights s WHERE s.city=n.city))/COUNT(*) AS margin_per_order FROM night n GROUP BY city ORDER BY margin_per_order LIMIT 1;

-- Q8
SELECT 100.0*AVG(n>=2) AS repeat_pct FROM (SELECT customer_id,COUNT(*) AS n FROM night GROUP BY customer_id);

-- Q9
SELECT band,100.0*SUM(refund)/SUM(gmv) AS refund_pct FROM post GROUP BY band;

-- Q10
SELECT duplicate_rows FROM audit;

-- Q11
SELECT raw_utc FROM audit;

-- Q12
WITH rates AS (SELECT a.experiment_group,COUNT(n.order_id)*1.0/COUNT(DISTINCT a.customer_id) AS orders_per_user FROM assignment a LEFT JOIN night n ON a.customer_id=n.customer_id GROUP BY a.experiment_group) SELECT MAX(CASE WHEN experiment_group='free_delivery' THEN orders_per_user END) AS free_delivery,MAX(CASE WHEN experiment_group='control' THEN orders_per_user END) AS control,100.0*(MAX(CASE WHEN experiment_group='free_delivery' THEN orders_per_user END)/MAX(CASE WHEN experiment_group='control' THEN orders_per_user END)-1) AS lift_pct FROM rates;