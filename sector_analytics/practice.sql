-- Run this file with python practice.py or copy one query at a time into a SQLite editor.
-- Try changing AAPL to another ticker and 5 to 10.

-- 1. Two aliases let each row look up two different companies.
SELECT p.ticker_a, a.sector AS sector_a, p.ticker_b, b.sector AS sector_b,
       ROUND(1 - p.distance * p.distance / 2.0, 4) AS r
FROM pairs p
LEFT JOIN companies a ON p.ticker_a = a.ticker
LEFT JOIN companies b ON p.ticker_b = b.ticker
ORDER BY p.ticker_a, p.ticker_b LIMIT 5;

-- 2. Why use LEFT JOIN? Switch it to INNER JOIN here and see what disappears.
SELECT t.ticker
FROM tickers t LEFT JOIN companies c ON t.ticker = c.ticker
WHERE c.ticker IS NULL
ORDER BY t.ticker;

-- 3. Calculate the two numbers you want to see in Power BI.
SELECT pair_type, COUNT(*) AS unique_pairs, ROUND(AVG(correlation), 6) AS avg_r
FROM matched
GROUP BY pair_type;

-- 4. The powerbi view lets either stock in a pair be the focus ticker.
SELECT Ticker, Peer, PeerSector, ROUND(Correlation, 4) AS r
FROM powerbi
WHERE Ticker = 'AAPL'
ORDER BY Correlation DESC
LIMIT 5;

-- 5. Which sectors have the highest internal correlations?
SELECT sector_a, COUNT(*) AS unique_pairs, ROUND(AVG(correlation), 4) AS avg_r
FROM matched
WHERE sector_a = sector_b
GROUP BY sector_a
ORDER BY avg_r DESC;
