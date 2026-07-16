-- exploratory_queries.sql
-- Nifty100 Data Foundation — Sprint 1, Day 07 wrap-up & demo
-- Run against db/nifty100.db, e.g.: sqlite3 db/nifty100.db < notebooks/exploratory_queries.sql

-- ============================================================
-- Query 1: Row counts per table (quick data-foundation sanity check)
-- ============================================================
SELECT 'companies' AS table_name, COUNT(*) AS row_count FROM companies
UNION ALL SELECT 'sectors', COUNT(*) FROM sectors
UNION ALL SELECT 'profit_and_loss', COUNT(*) FROM profit_and_loss
UNION ALL SELECT 'balance_sheet', COUNT(*) FROM balance_sheet
UNION ALL SELECT 'cash_flow', COUNT(*) FROM cash_flow
UNION ALL SELECT 'financial_ratios', COUNT(*) FROM financial_ratios
UNION ALL SELECT 'stock_prices', COUNT(*) FROM stock_prices
UNION ALL SELECT 'peer_groups', COUNT(*) FROM peer_groups
UNION ALL SELECT 'documents', COUNT(*) FROM documents
UNION ALL SELECT 'pros_and_cons', COUNT(*) FROM pros_and_cons;


-- ============================================================
-- Query 2: Number of companies per sector
-- ============================================================
SELECT s.sector_name, COUNT(c.company_id) AS n_companies
FROM sectors s
LEFT JOIN companies c ON c.sector_id = s.sector_id
GROUP BY s.sector_name
ORDER BY n_companies DESC;


-- ============================================================
-- Query 3: Top 10 companies by latest fiscal-year net profit
-- ============================================================
SELECT c.company_name, c.ticker, p.fiscal_year, p.net_profit_cr
FROM profit_and_loss p
JOIN companies c ON c.company_id = p.company_id
WHERE p.fiscal_year = (SELECT MAX(fiscal_year) FROM profit_and_loss)
ORDER BY p.net_profit_cr DESC
LIMIT 10;


-- ============================================================
-- Query 4: 5-year revenue CAGR per company (most recent 5 fiscal years on file)
-- ============================================================
WITH ranked AS (
    SELECT company_id, fiscal_year, sales_cr,
           ROW_NUMBER() OVER (PARTITION BY company_id ORDER BY fiscal_year DESC) AS rn_desc,
           ROW_NUMBER() OVER (PARTITION BY company_id ORDER BY fiscal_year ASC)  AS rn_asc
    FROM profit_and_loss
),
latest AS (SELECT company_id, sales_cr AS latest_sales FROM ranked WHERE rn_desc = 1),
earliest5 AS (SELECT company_id, sales_cr AS base_sales FROM ranked WHERE rn_desc = 5)
SELECT c.company_name, c.ticker,
       ROUND((POWER(l.latest_sales / e.base_sales, 1.0/4) - 1) * 100, 2) AS revenue_cagr_pct
FROM latest l
JOIN earliest5 e ON e.company_id = l.company_id
JOIN companies c ON c.company_id = l.company_id
ORDER BY revenue_cagr_pct DESC
LIMIT 15;


-- ============================================================
-- Query 5: Companies with declining ROE over the last 3 fiscal years on file
-- ============================================================
WITH ranked AS (
    SELECT company_id, fiscal_year, roe_pct,
           ROW_NUMBER() OVER (PARTITION BY company_id ORDER BY fiscal_year DESC) AS rn
    FROM financial_ratios
)
SELECT c.company_name, c.ticker,
       MAX(CASE WHEN r.rn = 3 THEN r.roe_pct END) AS roe_3yr_ago,
       MAX(CASE WHEN r.rn = 1 THEN r.roe_pct END) AS roe_latest
FROM ranked r
JOIN companies c ON c.company_id = r.company_id
WHERE r.rn IN (1, 3)
GROUP BY c.company_id
HAVING roe_latest < roe_3yr_ago
ORDER BY (roe_3yr_ago - roe_latest) DESC
LIMIT 15;


-- ============================================================
-- Query 6: Average debt-to-equity ratio by sector (latest fiscal year)
-- ============================================================
SELECT s.sector_name, ROUND(AVG(fr.debt_to_equity), 2) AS avg_debt_to_equity
FROM financial_ratios fr
JOIN companies c ON c.company_id = fr.company_id
JOIN sectors s ON s.sector_id = c.sector_id
WHERE fr.fiscal_year = (SELECT MAX(fiscal_year) FROM financial_ratios)
GROUP BY s.sector_name
ORDER BY avg_debt_to_equity DESC;


-- ============================================================
-- Query 7: Latest close price and 1-year price return per company
-- ============================================================
WITH price_ranked AS (
    SELECT company_id, price_date, close,
           ROW_NUMBER() OVER (PARTITION BY company_id ORDER BY price_date DESC) AS rn
    FROM stock_prices
),
latest_price AS (SELECT company_id, close AS latest_close FROM price_ranked WHERE rn = 1),
year_ago_price AS (SELECT company_id, close AS close_1y_ago FROM price_ranked WHERE rn = 13)
SELECT c.company_name, c.ticker, lp.latest_close, ya.close_1y_ago,
       ROUND((lp.latest_close / ya.close_1y_ago - 1) * 100, 2) AS one_year_return_pct
FROM latest_price lp
JOIN year_ago_price ya ON ya.company_id = lp.company_id
JOIN companies c ON c.company_id = lp.company_id
ORDER BY one_year_return_pct DESC
LIMIT 15;


-- ============================================================
-- Query 8: Companies whose cash flow from operations exceeds net profit
-- (a common quality-of-earnings signal)
-- ============================================================
SELECT c.company_name, c.ticker, cf.fiscal_year, cf.cf_operations_cr, p.net_profit_cr,
       ROUND(cf.cf_operations_cr / NULLIF(p.net_profit_cr, 0), 2) AS cfo_to_np_ratio
FROM cash_flow cf
JOIN profit_and_loss p ON p.company_id = cf.company_id AND p.fiscal_year = cf.fiscal_year
JOIN companies c ON c.company_id = cf.company_id
WHERE cf.fiscal_year = (SELECT MAX(fiscal_year) FROM cash_flow)
  AND p.net_profit_cr > 0
  AND cf.cf_operations_cr > p.net_profit_cr
ORDER BY cfo_to_np_ratio DESC
LIMIT 15;


-- ============================================================
-- Query 9: Peer group comparison — ROE ranking within sector
-- ============================================================
SELECT s.sector_name, c.company_name, c.ticker, fr.roe_pct,
       RANK() OVER (PARTITION BY s.sector_id ORDER BY fr.roe_pct DESC) AS sector_roe_rank
FROM financial_ratios fr
JOIN companies c ON c.company_id = fr.company_id
JOIN sectors s ON s.sector_id = c.sector_id
WHERE fr.fiscal_year = (SELECT MAX(fiscal_year) FROM financial_ratios)
ORDER BY s.sector_name, sector_roe_rank
LIMIT 30;


-- ============================================================
-- Query 10: Pros vs Cons count per company, sorted by most "Cons" flagged
-- ============================================================
SELECT c.company_name, c.ticker,
       SUM(CASE WHEN pc.type = 'Pro' THEN 1 ELSE 0 END) AS n_pros,
       SUM(CASE WHEN pc.type = 'Con' THEN 1 ELSE 0 END) AS n_cons
FROM pros_and_cons pc
JOIN companies c ON c.company_id = pc.company_id
GROUP BY c.company_id
ORDER BY n_cons DESC, n_pros ASC
LIMIT 15;
