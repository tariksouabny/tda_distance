"""Run with Python 3.9+ from any location. Uses only standard libraries."""
import csv
import math
import sqlite3
from pathlib import Path
from itertools import combinations
from contextlib import closing

ROOT = Path(__file__).resolve().parent
SRC = ROOT / 'inputs'
MATRIX = ROOT.parent / 'data' / 'processed' / 'distance_matrix.csv'
OUT = ROOT / 'output'


def key(raw):
    return raw.strip().upper().replace('.', '-')


def load():
    with (SRC / 'constituents.csv').open(encoding='utf-8-sig', newline='') as fh:
        companies = [(key(r['Symbol']), r['GICS Sector'].strip()) for r in csv.DictReader(fh)]
    if not companies or any(not k or not name for k, name in companies):
        raise ValueError('Missing company ticker or sector.')
    if len({k for k, _ in companies}) != len(companies):
        raise ValueError('Duplicate sector key after ticker normalization.')
    with MATRIX.open(encoding='utf-8-sig', newline='') as fh:
        reader = csv.reader(fh)
        keys = [key(x) for x in next(reader, [])[1:]]
        if len(keys) < 2 or not all(keys) or len(keys) != len(set(keys)):
            raise ValueError('Expected at least two distinct nonblank tickers.')
        matrix = {}
        for row in reader:
            if len(row) != len(keys) + 1 or key(row[0]) in matrix:
                raise ValueError('Invalid matrix row width or duplicate row.')
            matrix[key(row[0])] = dict(zip(keys, map(float, row[1:])))
    if set(matrix) != set(keys):
        raise ValueError('Matrix row and column tickers differ.')
    for a in keys:
        if not math.isclose(matrix[a][a], 0, abs_tol=1e-6):
            raise ValueError(f'Nonzero diagonal at {a}')
        for b, x in matrix[a].items():
            if not 0 <= x <= 2 or not math.isclose(x, matrix[b][a], abs_tol=1e-7):
                raise ValueError(f'Invalid or asymmetric distance for {a} and {b}')
    return companies, matrix


def export(db, filename, sql):
    cur = db.execute(sql)
    with (OUT / filename).open('w', encoding='utf-8', newline='') as fh:
        writer = csv.writer(fh)
        writer.writerow([col[0] for col in cur.description])
        writer.writerows(cur)


def build():
    companies, matrix = load()
    OUT.mkdir(exist_ok=True)
    temp = OUT / 'market_build.tmp'
    if temp.exists():
        temp.unlink()
    with closing(sqlite3.connect(temp)) as db:
        db.executescript("""
          CREATE TABLE companies(ticker TEXT PRIMARY KEY, sector TEXT NOT NULL);
          CREATE TABLE tickers(ticker TEXT PRIMARY KEY);
          CREATE TABLE pairs(ticker_a TEXT, ticker_b TEXT, distance REAL NOT NULL,
                             PRIMARY KEY(ticker_a,ticker_b), CHECK(ticker_a < ticker_b));
        """)
        db.executemany('INSERT INTO companies VALUES (?,?)', companies)
        db.executemany('INSERT INTO tickers VALUES (?)', ((x,) for x in matrix))
        db.executemany('INSERT INTO pairs VALUES (?,?,?)',
                       ((a,b,matrix[a][b]) for a,b in combinations(sorted(matrix),2)))
        db.executescript((ROOT / 'analysis.sql').read_text(encoding='utf-8'))
        missing = """SELECT t.ticker FROM tickers t
                     LEFT JOIN companies c ON t.ticker=c.ticker
                     WHERE c.ticker IS NULL ORDER BY t.ticker"""
        n = len(matrix)
        misses = [r[0] for r in db.execute(missing)]
        m = n - len(misses)
        total = db.execute('SELECT COUNT(*) FROM labeled').fetchone()[0]
        kept = db.execute('SELECT COUNT(*) FROM matched').fetchone()[0]
        if m < 2 or total != math.comb(n,2) or kept != math.comb(m,2):
            raise ValueError('Check sector coverage, ticker keys and pair counts.')
        rows, distinct = db.execute('SELECT COUNT(*), COUNT(DISTINCT PairID) FROM powerbi').fetchone()
        if rows != 2*kept or distinct != kept:
            raise ValueError('Unexpected pair duplication in Power BI view.')
        summary = [f'{n} tickers | {m} classified | {len(misses)} unmatched',
                   'Review unmatched symbols: ' + ', '.join(misses),
                   f'{total:,} original pairs | {kept:,} matched | {total-kept:,} excluded',
                   f'{rows:,} directed rows in Pairs.csv | {distinct:,} distinct PairIDs']
        averages = {}
        for label, count, r in db.execute('SELECT pair_type, COUNT(*), AVG(correlation) FROM matched GROUP BY pair_type'):
            averages[label] = r
            summary.append(f'{label}: {count:,} unique pairs, average correlation {r:.6f}')
        within = averages.get('Same sector')
        cross = averages.get('Different sectors')
        if within is not None and cross:
            summary.append(f'Sector premium: {(within - cross) / cross:.2%}')
        else:
            summary.append('Sector premium: undefined')
        export(db, 'unmatched.csv', missing)
        export(db, 'Pairs.csv', 'SELECT * FROM powerbi')
        export(db, 'sector_check.csv', """SELECT Sector, PeerSector, COUNT(DISTINCT PairID) AS UniquePairs,
               ROUND(AVG(Correlation),6) AS MeanCorrelation FROM powerbi
               GROUP BY Sector,PeerSector ORDER BY Sector,PeerSector""")
        report = '\n'.join(summary)
        (OUT/'checks.txt').write_text(report+'\n', encoding='utf-8')
        db.commit()
    temp.replace(OUT/'market.sqlite')
    print(report)


if __name__ == '__main__':
    build()
