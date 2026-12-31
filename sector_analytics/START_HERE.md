# Do stocks in the same sector move together more closely?

Use the distance matrix from your TDA project to make a one-page Power BI report. You can work offline after extracting this folder. The prepared database and CSV are included so you can check your own work. The Power BI report is yours to build.

## 1. Reproduce the results with SQL

Open the extracted sector_lab folder in VS Code and choose Terminal → New Terminal. Use Python 3.9 or later. No extra Python packages or database server are required.

    python build.py
    python practice.py

On Windows, try py instead of python if necessary. The build command replaces the generated files in output. Close the database and CSV before rebuilding. Your input files stay intact.

Read analysis.sql alongside build.py. Python validates the matrix, takes one triangle without its diagonal, and writes two main tables into output/market.sqlite. Each row of pairs holds two different ticker symbols and their distance. Each row of companies gives one ticker its sector. A third table, tickers, is the original list for coverage checks.

**Why use the same lookup twice?** A single stock pair has two tickers. The first LEFT JOIN finds the sector for stock A. The second finds it for stock B. Missing labels stay visible as NULL. Check output/unmatched.csv before excluding them. Never treat missing labels as evidence that two stocks are in different sectors.

Your distance formula is d = sqrt(2 × (1 − r)). Solving for r gives 1 − d²/2. A distance of 0 means a correlation of 1, and a distance of 2 means −1. The model uses this formula on each pair before taking averages.

Open practice.sql, change the ticker in exercise 4, rerun python practice.py and explain why the order changes. Then write a query for the strongest cross-sector match for your chosen ticker. Add AND PairType = 'Different sectors' to its WHERE condition and use LIMIT 1.

## 2. Make the report in Power BI Desktop on Windows

1. Open a blank report. Choose Home → Get data → Text/CSV. Select output/Pairs.csv. Use a comma delimiter and choose Transform Data.
2. Name the query **Pairs**. Set Correlation to Decimal Number and every other column to Text. If your locale uses decimal commas, use Change Type → Using Locale → Decimal Number and English (United States). Choose Close & Apply.
3. Select Pairs in the Data pane and choose New measure. Paste one formula from Measures.dax at a time, starting with Average r. Press Enter, choose New measure again, and repeat. Use 3 decimal places for correlations and the gap. Use whole numbers with thousands separators for counts.
4. Give the page the title **Do stocks in the same sector move together more closely?** Use the included Heatmap.svg as a visual reference. Build the matrix with Power BI fields so it responds to filters.
5. Save your work as SectorSimilarity.pbix. To refresh after rebuilding the CSV in the same folder, use Home → Refresh.

| Visual | Fields | Check with no filters |
| --- | --- | --- |
| Three cards across the top | Unique pairs, Same sector r, Cross sector r | 104,196 · 0.497 · 0.405 |
| Matrix | Rows = Sector, Columns = PeerSector, Values = Average r | 11 sectors on each axis. Utilities × Utilities is 0.649. |
| Clustered bar chart | Y = Sector, X = Average r, Legend = PairType | Two bars per sector. Use a zero baseline. |
| Dropdown slicer | Ticker, search enabled, single selection for exploring one stock | Select AAPL. Unique pairs becomes 456. Clear to restore the full report. |
| Optional detail table | Peer, PeerSector, Average r, sorted descending | With AAPL selected, ADBE is first at 0.868. |

For the matrix, open the menu beside Average r in Values. Choose Conditional formatting → Background color and select a light-to-dark gradient. Turn off row and column totals. If Power BI shows a sum, use the Average r measure. For a count use Unique pairs. The extra Gap measure should show 0.093 with no filters, calculated before rounding. The Stocks card counts distinct focus tickers, so it changes to 1 when you select AAPL.

## 3. Reconcile your numbers

- 473 stocks yield 473 × 472 / 2 = 111,628 distinct non-self pairs. The current sector list matched 457 symbols, leaving 16 unmatched. This rules out 7,432 pairs for sector comparisons.
- The matched view holds 104,196 pairs. The same-sector group has 11,594 pairs with mean r of 0.497478. The other 92,602 pairs have mean r of 0.404644.
- Pairs.csv contains 208,392 rows. Each pair appears once in each direction so a ticker can always be selected on the left. Both directions use the same PairID. DISTINCTCOUNT counts the pair once. With no filters each pair has the same weight. A single Ticker selection keeps one direction for each of its peers. Selecting several focus tickers can overweight pairs internal to that selection, so use one ticker or clear the filter.
- Compare the matrix with output/sector_check.csv. This is a cross-check only. Do not append it to Pairs.csv or sum the unique pair counts across mirrored cells.
- These are descriptive correlations for one saved matrix. The sector list reflects a later snapshot, and the source project uses current membership and unadjusted prices. Tickers can change or be reused. The matrix alone does not confirm its exact dates. Avoid claims about historical composition, trends over time, causality or future returns.

## 4. Show your work

Save the report and take a screenshot with no filters. Put the screenshot, your own SQL, a short explanation of how you checked the joins and one observation about the heatmap in your project README. You can describe the finished report as a SQL and Power BI extension to your existing market project. The connection here uses an exported CSV, so describe it as an import.

## Sources and reuse

- [Your project and distance definition](https://github.com/tariksouabny/tda_distance) and [input matrix](https://github.com/tariksouabny/tda_distance/blob/main/data/processed/distance_matrix.csv). The included file is a local copy for your project.
- [Ticker and sector data](https://github.com/datasets/s-and-p-500-companies) from Wikipedia contributors, [List of S&P 500 companies](https://en.wikipedia.org/wiki/List_of_S%26P_500_companies), under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). The sector lookup is a snapshot. The adapted sector data are normalized, joined and aggregated under the same license. Preserve attribution and the license when sharing the adapted data.
- [Power BI Desktop](https://learn.microsoft.com/en-us/power-bi/fundamentals/desktop-get-the-desktop), [CSV import](https://learn.microsoft.com/en-us/power-query/connectors/textcsv), [measures](https://learn.microsoft.com/en-us/power-bi/transform-model/desktop-tutorial-create-measures/), [matrix](https://learn.microsoft.com/en-us/power-bi/visuals/power-bi-visualization-matrix-visual) and [conditional formatting](https://learn.microsoft.com/en-us/power-bi/create-reports/desktop-conditional-table-formatting).
