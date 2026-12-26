import os
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

from agency_config import read_json
from migrate_milestones import revision
from reviewed_milestone_updates import apply_reviewed
from test_agency_config import setup_repo, write


class ReviewedMilestoneTests(unittest.TestCase):
    def test_milestone_only_update_and_noop(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            agency = setup_repo(root, ('a',))['agencies'][0]
            snapshot = root / agency['databasePath']
            metadata = root / agency['metadataPath']
            manifest = root / 'src/lib/data/agencies/a/milestone-revisions.json'
            approved = root / 'scrape_data/reviewed-milestones/a.json'
            write(snapshot, [{'url': 'https://camp-fire.jp/projects/123/view', 'finalGoalYen': 200000}])
            write(metadata, {'schemaVersion': 1, 'agencyId': 'a', 'updatedAt': '2020-01-01T00:00:00Z'})
            old_rev = revision([[100000, '旧内容']])
            write(manifest, {'schemaVersion': 1, 'agencyId': 'a', 'revisions': {'123': old_rev}})
            write(approved, {'schemaVersion': 1, 'agencyId': 'a', 'projects': [{
                'projectId': '123', 'reviewed': True, 'finalGoalThousandYen': 200,
                'milestones': [{'amountThousandYen': 100, 'unlock': '新内容'}]}]})
            with closing(sqlite3.connect(':memory:')) as db:
                db.row_factory = sqlite3.Row
                db.executescript((Path(__file__).parent / 'milestones.sql').read_text(encoding='utf-8'))
                db.execute('INSERT INTO milestones VALUES (?,?,?,?,?,?)', ('a', '123', old_rev, 1, 100, '旧内容'))
                def run(sql, params, token):
                    cursor = db.execute(sql, params)
                    return [dict(row) for row in cursor.fetchall()] if cursor.description else []
                with patch.dict(os.environ, {'CLOUDFLARE_D1_READ_TOKEN': 'r', 'CLOUDFLARE_D1_WRITE_TOKEN': 'w'}):
                    changed = apply_reviewed('a', root, run)
                    self.assertTrue(changed)
                    self.assertEqual(read_json(snapshot)[0]['finalGoalYen'], 200000)
                    self.assertNotEqual(read_json(metadata)['updatedAt'], '2020-01-01T00:00:00Z')
                    self.assertNotEqual(read_json(manifest)['revisions']['123'], old_rev)
                    self.assertEqual(db.execute('SELECT count(*) FROM milestones').fetchone()[0], 2)
                    self.assertEqual(apply_reviewed('a', root, run), [])


if __name__ == '__main__':
    unittest.main()
