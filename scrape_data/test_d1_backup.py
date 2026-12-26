import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

from d1_backup import backup, restore


class D1BackupTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / 'backup.json'
        self.source = sqlite3.connect(':memory:')
        self.target = sqlite3.connect(':memory:')
        self.addCleanup(self.source.close)
        self.addCleanup(self.target.close)
        schema = (Path(__file__).parent / 'milestones.sql').read_text(encoding='utf-8')
        for db in (self.source, self.target):
            db.row_factory = sqlite3.Row
            db.executescript(schema)
        self.source.executemany('INSERT INTO milestones VALUES (?,?,?,?,?,?)',
                                [('a', str(i), 'a' * 64, 1, 100, f'目標{i}') for i in range(1, 35)])

    def query(self, db):
        def run(sql, params):
            cursor = db.execute(sql, params)
            return [dict(row) for row in cursor.fetchall()] if cursor.description else []
        return run

    def test_backup_restore_retry_and_corruption(self):
        backup(self.path, self.query(self.source), 'abc')
        restore(self.path, self.query(self.target), self.query(self.target))
        restore(self.path, self.query(self.target), self.query(self.target))
        self.assertEqual(self.target.execute('SELECT count(*) FROM milestones').fetchone()[0], 34)
        data = json.loads(self.path.read_text(encoding='utf-8'))
        data['rows'][0]['unlock'] = 'changed'
        self.path.write_text(json.dumps(data), encoding='utf-8')
        with self.assertRaises(ValueError):
            restore(self.path, self.query(self.target), self.query(self.target))

    def test_conflicting_target_is_not_overwritten(self):
        backup(self.path, self.query(self.source), 'abc')
        self.target.execute('INSERT INTO milestones VALUES (?,?,?,?,?,?)',
                            ('a', '1', 'a' * 64, 1, 100, 'conflict'))
        with self.assertRaises(ValueError):
            restore(self.path, self.query(self.target), self.query(self.target))
        self.assertEqual(self.target.execute('SELECT count(*) FROM milestones').fetchone()[0], 1)


if __name__ == '__main__':
    unittest.main()
