# tda_distance

How does the structure of relationships between stocks change around a market crash?

I built a Python pipeline that turns S&P 500 return correlations into distances, computes persistent homology, and draws interactive Mapper graphs. Looking at the clusters made me wonder whether stocks in the same sector moved together more closely. I used the same distance matrix to investigate that question in SQLite and Power BI.

[Explore the interactive Mapper graph](https://tariksouabny.github.io/tda_distance/) · [Download the Power BI report (.pbix)](sector_analytics/dashboard/sector-dashboard.pbix?raw=true)

## Sector correlations

![Power BI dashboard showing 457 stocks, 104,196 unique pairs, a 22.9% sector premium, and the sector correlation matrix](sector_analytics/dashboard/dashboard.png)

In this sample, the average correlation was **22.94% higher** for stocks in the same sector. I calculated the relative difference using the cross-sector mean as the denominator. The absolute difference was 0.092834.

| Stock pairs | Unique pairs | Mean return correlation |
| --- | ---: | ---: |
| Same sector | 11,594 | 0.497478 |
| Different sectors | 92,602 | 0.404644 |
| Total | 104,196 | |

The pattern varied by sector. Utilities had the highest within-sector mean at 0.649. For Communication Services, the mean was 0.352 within the sector and 0.378 with stocks outside it.

### How I checked the data

I checked the saved matrix against the cached daily returns. It matches the 40 trading observations from December 31, 2019 through February 27, 2020. The matrix itself carries no dates.

The [build script](sector_analytics/build.py) normalizes ticker symbols, rejects duplicate keys, and checks the matrix labels, symmetry, diagonal and distance range. It takes one triangle of the matrix without the diagonal. The [SQL views](sector_analytics/analysis.sql) convert each distance back to a correlation using $\rho_{ij} = 1 - d(i,j)^2/2$ before averaging.

I used two `LEFT JOIN`s on the same sector lookup, one for each stock in a pair. This kept missing labels visible. Of 473 tickers, 457 matched and 16 were unmatched. I excluded the 7,432 pairs with a missing label and checked that the remaining count was $457 \times 456 / 2 = 104{,}196$.

The sector list comes from a later snapshot. Ticker changes and reuse can affect the matches. These averages describe one window and a particular set of stocks.

### Reproduce the sector analysis

Run the sector build from the repository root before running the TDA pipeline, which overwrites the saved matrix. The build uses the Python 3.9+ standard library, `data/processed/distance_matrix.csv` and `sector_analytics/inputs/constituents.csv`.

```bash
python sector_analytics/build.py
```

The build writes the counts and averages to `sector_analytics/output/checks.txt` and lists missing symbols in `unmatched.csv`. Power BI imports `Pairs.csv` from the same directory. Each pair appears in both directions for the heatmap and ticker selector, with one shared `PairID`.

In Power BI Desktop, open the PBIX and choose **Home → Transform data → Data source settings → Change Source**. Select your local `sector_analytics/output/Pairs.csv`, apply the change and refresh. The [sector guide](sector_analytics/README.md) covers the SQL views, validation checks and [DAX measures](sector_analytics/Measures.dax).

The sector lookup comes from Wikipedia contributors via the S&P 500 companies dataset. I normalized the tickers, joined the sectors to the stock pairs and aggregated the results. The sector data and these adaptations are shared under CC BY-SA 4.0. [Wikipedia](https://en.wikipedia.org/wiki/List_of_S%26P_500_companies) · [Dataset](https://github.com/datasets/s-and-p-500-companies) · [License](https://creativecommons.org/licenses/by-sa/4.0/)

## Research motivation

Individual price charts show how each stock moves. I wanted to investigate how stocks move relative to one another, and whether topology could help describe the structure of those relationships.

The current approach treats each stock as a point whose relationships to other stocks are determined by its recent returns. Persistent homology examines connected components and loops across distance thresholds. Mapper provides a complementary visualization of overlapping clusters.

The research is exploratory. A topological feature can suggest a question to investigate, but its presence alone gives me little basis for an economic explanation or a trading signal.

## Current implementation

The Python pipeline runs in six steps.

1. Loads an S&P 500 ticker list and historical market data, using local caches when available.
2. Calculates daily returns and filters assets with missing return observations.
3. Selects a historical window before the analysis date.
4. Converts Pearson correlations into a distance matrix.
5. Uses Ripser to compute persistent homology in dimensions 0 and 1.
6. Exports a persistence diagram, an interactive Mapper graph, and the distance matrix.

The code also includes command-line configuration, logging, and tests for configuration, data handling, error cases and the sector analysis.

## From correlations to distances

For stocks $i$ and $j$, the distance is

$$
d(i,j) = \sqrt{2(1-\rho_{ij})}
$$

Here $\rho_{ij}$ is the Pearson correlation between their returns within the selected window.

The distance ranges from 0 to 2.

- Correlation of **1** gives distance **0**.
- Correlation of **0** gives distance **√2**.
- Correlation of **−1** gives distance **2**.

The construction corresponds to Euclidean distance between centered, unit-normalized return vectors. It gives the analysis a geometric representation of how assets move together.

## Two views of market structure

### Persistent homology

Ripser takes the distance matrix and computes two kinds of features.

- **H₀** tracks connected components and the thresholds at which they merge.
- **H₁** tracks loops and the thresholds over which they persist.

The results are saved as persistence diagrams.

### Mapper

The visualization uses a two-dimensional multidimensional-scaling projection as its lens, an overlapping cover, and DBSCAN clustering with correlation distance.

The interactive demo uses the February 19, 2020 analysis. Open [index.html](index.html) in a browser or use the hosted graph above. Hover over a node to see the tickers in that cluster. Mapper and persistent homology are separate analyses. A loop in the Mapper graph can differ from an H₁ feature in a persistence diagram.

## Running the pipeline

Use Python 3.10 or later. From the repository root, install the dependencies.

```bash
pip install -r requirements.txt
```

Run an analysis with an explicit date range and lookback.

```bash
python main.py run --start-date 2018-01-01 --end-date 2020-03-01 --crash-eve-date 2020-02-19 --lookback 40
```

The lookback counts rows of trading observations. The selected window excludes the resolved analysis date. For a non-trading date, the pipeline uses the preceding available observation as the cutoff.

To regenerate the matrix used for the sector analysis from the checked-in returns, use the same command with `--crash-eve-date 2020-02-28` and `--lookback 40`.

```bash
# Load or download the market data
python main.py download --start-date 2018-01-01 --end-date 2020-03-01

# Check whether expected output files exist
python main.py report --crash-eve-date 2020-02-19

# See available options
python main.py --help

# Run the full suite (the data download tests require internet access)
python -m unittest discover -s tests

# Run the sector tests offline
python -m unittest tests.test_sector_analytics
```

The optional `--config` argument accepts **JSON** only.

## Outputs

The pipeline writes the following files by default.

- Persistence diagrams and interactive HTML graphs to `outputs/figures/`.
- A labeled distance matrix to `data/processed/distance_matrix.csv`.
- Logs to `outputs/logs/`.

The default distance-matrix file is overwritten on subsequent runs.

## Current limitations

- **Historical membership** introduces survivorship and selection bias because the ticker source uses current S&P 500 membership for historical analysis.
- **Data preparation** uses unadjusted closing prices. Corporate actions and missing-data filtering can affect the resulting relationships.
- **Cache coverage** matters because the pipeline reuses existing caches without downloading missing dates. Check coverage before changing the analysis period.
- **Parameter sensitivity** still needs systematic study. The lookback length, Mapper cover and clustering settings can change the output.
- **Interpretation** remains limited to the observed data. Whether these topological features predict market outcomes is an open question.

## Direction of development

The next stage is to separate the S&P 500 example from the underlying analysis tools and build a reusable library.

- Support for user-provided financial datasets.
- A documented Python API for distance construction and topological analysis.
- Rolling-window comparisons across market conditions.
- Configurable Mapper and clustering parameters.
- Stronger data validation, cache handling, and mathematical tests.
- Comparisons with simpler correlation and clustering baselines.
