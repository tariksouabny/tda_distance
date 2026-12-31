# Do stocks in the same sector move together more closely?

I used the distance matrix from my S&P 500 topology project to compare correlations within and across sectors. SQLite computes the averages over distinct stock pairs. Power BI lets me explore the same data by sector or by ticker.

## Reproduce the results

From the repository root, run the following command with Python 3.9 or later. The build uses the standard library and works offline.

```bash
python sector_analytics/build.py
```

The inputs are the [distance matrix](../data/processed/distance_matrix.csv) and the [sector snapshot](inputs/constituents.csv). Run the build before experimenting with the TDA pipeline. Each pipeline run overwrites the default matrix. To recreate this one from the cached returns, use the February 28, 2020 cutoff with a 40-observation lookback. The window ends on February 27 because the pipeline excludes the cutoff date.

Close any open database or CSV files before rebuilding. The script replaces the following files in `output/`.

| File | Contents |
| --- | --- |
| `market.sqlite` | Ticker and sector tables, stock pairs and SQL views |
| `checks.txt` | Coverage, pair counts, average correlations and relative premium |
| `unmatched.csv` | Matrix tickers missing from the sector lookup |
| `Pairs.csv` | Both directions of every classified pair for Power BI |
| `sector_check.csv` | Counts and mean correlations for each cell of the heatmap |

## From distances to stock pairs

[build.py](build.py) trims whitespace, capitalizes tickers and replaces periods with hyphens so `BRK.B` and `BRK-B` match. It rejects duplicate keys after normalization and missing sector labels in the lookup. It checks that the matrix has the same unique tickers on both axes, a near-zero diagonal, symmetric entries and distances between 0 and 2.

I used one triangle of the matrix, excluding the diagonal. The `pairs` table stores the two tickers in alphabetical order with a composite primary key. This gives $n(n-1)/2$ pairs for $n$ distinct tickers.

The [SQL](analysis.sql) joins `pairs` to `companies` twice, once for each ticker. The two `LEFT JOIN`s in `labeled` retain missing sectors as `NULL`. A separate lookup from `tickers` to `companies` lists each unmatched ticker once. Only then does `matched` keep pairs with two known sectors and compare their labels.

For each pair I inverted the original distance formula before taking the mean.

$$
d_{ij} = \sqrt{2(1-\rho_{ij})}
\qquad
\rho_{ij} = 1 - \frac{d_{ij}^2}{2}
$$

A distance of 0 gives a correlation of 1, $\sqrt{2}$ gives 0 and 2 gives −1.

## Check the snapshot

Of the 473 tickers, 457 matched and 16 were missing from the lookup. The build checks the pair counts before and after the joins. Of 111,628 original pairs, 7,432 had at least one missing label, leaving 104,196.

Run this query in a SQLite editor against `market.sqlite` to check the averages.

```sql
SELECT pair_type, COUNT(*) AS unique_pairs, ROUND(AVG(correlation), 6) AS mean_r
FROM matched
GROUP BY pair_type;
```

| Pair type | Unique pairs | Mean correlation |
| --- | ---: | ---: |
| Same sector | 11,594 | 0.497478 |
| Different sectors | 92,602 | 0.404644 |

I calculated the sector premium as $(r_{\mathrm{within}} - r_{\mathrm{cross}}) / r_{\mathrm{cross}}$ using unrounded means. The difference of 0.092834 corresponds to a **22.94%** increase relative to the cross-sector mean.

The matrix matches the 40 daily return observations from December 31, 2019 through February 27, 2020 in the price cache. The sector list comes from a later snapshot. Membership changes, ticker reuse, missing returns and unadjusted closing prices can affect the results. This comparison describes one window and cannot establish a trend or a causal effect.

## Refresh the Power BI report

1. Download the [PBIX file](dashboard/sector-dashboard.pbix?raw=true) and open it in Power BI Desktop on Windows.
2. In **Home → Transform data → Data source settings**, select the CSV source and choose **Change Source**. Browse to your local `sector_analytics/output/Pairs.csv`.
3. Apply the changes and choose **Home → Refresh**. For subsequent builds at the same path, refresh the report again.

The imported table is named `Pairs`. For a new report, choose **Get data → Text/CSV** and use a comma delimiter. Set `Correlation` to Decimal Number and the other six columns to Text. If your locale uses decimal commas, choose **Change Type → Using Locale → English (United States)** for `Correlation`. Add the [six measures](Measures.dax) individually. Use whole numbers for counts, three decimals for correlations and a percentage for Sector Premium.

The `powerbi` view uses `UNION ALL` to swap the ticker and peer for each pair. This gives 208,392 rows with 104,196 distinct `PairID` values. Each pair has equal weight when the ticker filter is clear. Selecting several tickers counts pairs between selected stocks twice, so I use one ticker at a time.

The matrix uses `Sector` for rows, `PeerSector` for columns and **Average Correlation** for values. Compare the 11 × 11 grid with `sector_check.csv`. Utilities × Utilities should read 0.649. The two halves of the matrix count the same cross-sector pairs, so use the distinct IDs for the total. The column chart groups the same measure by `Sector` and `PairType`.

Enter `AAPL` in the ticker selector. The table should show 456 peers. Sort by **Average Correlation** in descending order to see ADBE first at 0.868. The stock count, pair count and two sector averages remove the `Ticker` filter, so the cards still show 457 stocks, 104,196 pairs, 0.497, 0.405 and 22.9%. Other filters, including the peer on each table row, still apply.

## Sources and reuse

- The distance definition and matrix come from my S&P 500 topology project. [Project](https://github.com/tariksouabny/tda_distance) · [Input matrix](../data/processed/distance_matrix.csv)
- The sector lookup uses `Symbol` and `GICS Sector` from the S&P 500 companies dataset, sourced from Wikipedia contributors. I normalized the symbols, joined the sector labels and aggregated the correlations. The sector data and these adaptations are shared under **CC BY-SA 4.0**. Keep the attribution and license when sharing the adapted data. [Dataset](https://github.com/datasets/s-and-p-500-companies) · [Wikipedia's List of S&P 500 companies](https://en.wikipedia.org/wiki/List_of_S%26P_500_companies) · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)
- Microsoft Power BI documentation. [Power BI Desktop](https://learn.microsoft.com/en-us/power-bi/fundamentals/desktop-get-the-desktop) · [CSV import](https://learn.microsoft.com/en-us/power-query/connectors/text-csv) · [Measures](https://learn.microsoft.com/en-us/power-bi/transform-model/desktop-tutorial-create-measures) · [Matrix](https://learn.microsoft.com/en-us/power-bi/visuals/power-bi-visualization-matrix-visual) · [Conditional formatting](https://learn.microsoft.com/en-us/power-bi/create-reports/desktop-conditional-table-formatting)
