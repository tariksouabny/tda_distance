-- Each row in pairs is one unordered pair of distinct stocks.
-- A LEFT JOIN keeps both tickers even if a classification is missing.
CREATE VIEW labeled AS
SELECT p.ticker_a, p.ticker_b, a.sector AS sector_a, b.sector AS sector_b,
       p.distance, 1.0 - p.distance * p.distance / 2.0 AS correlation
FROM pairs AS p
LEFT JOIN companies AS a ON a.ticker = p.ticker_a
LEFT JOIN companies AS b ON b.ticker = p.ticker_b;

-- Filter only after auditing the join. Missing labels are unknown, not cross-sector.
CREATE VIEW matched AS
SELECT *, CASE WHEN sector_a = sector_b THEN 'Same sector'
               ELSE 'Different sectors' END AS pair_type
FROM labeled WHERE sector_a IS NOT NULL AND sector_b IS NOT NULL;

-- Mirror pairs for a complete heatmap and a focus-ticker slicer.
-- The same PairID appears twice. Use DISTINCTCOUNT for unique pairs.
CREATE VIEW powerbi AS
SELECT ticker_a || '|' || ticker_b AS PairID, ticker_a AS Ticker, ticker_b AS Peer,
       sector_a AS Sector, sector_b AS PeerSector, pair_type AS PairType,
       ROUND(correlation, 10) AS Correlation
FROM matched
UNION ALL
SELECT ticker_a || '|' || ticker_b, ticker_b, ticker_a, sector_b, sector_a,
       pair_type, ROUND(correlation, 10)
FROM matched;

-- Check the results without duplicating any stock pair.
SELECT pair_type, COUNT(*) AS pairs, ROUND(AVG(correlation), 6) AS mean_r
FROM matched GROUP BY pair_type;
