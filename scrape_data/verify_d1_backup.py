"""Rehearse restoring a D1 backup to SQLite and compare its static exports."""
import json
import sqlite3
import sys
import tempfile
from contextlib import closing
from pathlib import Path

from d1_backup import restore
from export_d1_milestones import ROOT, export_details


def main(archive):
    with tempfile.TemporaryDirectory() as temporary, closing(sqlite3.connect(':memory:')) as db:
        db.row_factory = sqlite3.Row
        db.executescript((ROOT / 'scrape_data/milestones.sql').read_text(encoding='utf-8'))

        def query(sql, params):
            cursor = db.execute(sql, params)
            return [dict(row) for row in cursor.fetchall()] if cursor.description else []

        restore(archive, query, query)
        output = Path(temporary) / 'details'
        export_details(ROOT, output, query)
        expected = ROOT / 'build/details'
        actual_files = {file.relative_to(output) for file in output.rglob('*.json')}
        expected_files = {file.relative_to(expected) for file in expected.rglob('*.json')}
        if actual_files != expected_files:
            raise ValueError('Restored files do not match the Pages export')
        for name in actual_files:
            if json.loads((output / name).read_text(encoding='utf-8')) != json.loads((expected / name).read_text(encoding='utf-8')):
                raise ValueError(f'Restored milestone file differs: {name}')
        print(f'Backup restored locally and matched {len(actual_files)} Pages files.')


if __name__ == '__main__':
    main(Path(sys.argv[1]))
