"""Run read-only SQL exercises. Change practice.sql and run again."""
from pathlib import Path
import sqlite3
from contextlib import closing

root = Path(__file__).resolve().parent
path = root / 'output' / 'market.sqlite'
with closing(sqlite3.connect(path.as_uri() + '?mode=ro', uri=True)) as db:
    query = ''
    for line in (root / 'practice.sql').read_text(encoding='utf-8').splitlines():
        query += line + '\n'
        if sqlite3.complete_statement(query):
            result = db.execute(query)
            print('\n' + ' | '.join(column[0] for column in result.description))
            for row in result:
                print(' | '.join(str(x) for x in row))
            query = ''
    if query.strip():
        print('Incomplete query. End each query with a semicolon.')
