-- Gold-layer KPI queries. Runs on SQLite locally; syntax notes for Fabric
-- Warehouse (T-SQL) / Lakehouse SQL endpoint are inline.
-- 1) Daily revenue trend
SELECT sale_date, SUM(net_revenue) AS revenue, COUNT(*) AS transactions,
       SUM(units) AS units
FROM fact_sales GROUP BY sale_date ORDER BY sale_date;
-- 2) Revenue by category (SCD2 point-in-time product version)
SELECT p.category, SUM(f.net_revenue) AS revenue, SUM(f.units) AS units
FROM fact_sales f JOIN dim_product p ON f.product_key = p.product_key
GROUP BY p.category ORDER BY revenue DESC;
-- 3) Top stores
SELECT s.city, s.state, s.region, SUM(f.net_revenue) AS revenue
FROM fact_sales f JOIN dim_store s ON f.store_id = s.store_id
GROUP BY s.city, s.state, s.region ORDER BY revenue DESC;
-- 4) Channel mix
SELECT channel, COUNT(*) AS transactions, SUM(net_revenue) AS revenue,
       AVG(net_revenue) AS avg_transaction_value
FROM fact_sales GROUP BY channel;
-- 5) Discount leakage
SELECT category, SUM(gross_revenue - net_revenue) AS discount_given
FROM fact_sales f JOIN dim_product p ON f.product_key = p.product_key
GROUP BY category ORDER BY discount_given DESC;
-- 6) Weekend uplift (dim_date)
SELECT d.is_weekend, AVG(daily.revenue) AS avg_daily_revenue
FROM (SELECT sale_date, SUM(net_revenue) AS revenue FROM fact_sales GROUP BY sale_date) daily
JOIN dim_date d ON d.date = daily.sale_date GROUP BY d.is_weekend;
-- Fabric T-SQL: same queries work; use TOP 10 instead of LIMIT, and
-- FORMAT(sale_date,'yyyy-MM') for monthly rollups.
