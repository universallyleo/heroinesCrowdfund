import os
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import apply_update
import reviewed_milestone_updates
from agency_config import read_json
from migrate_milestones import revision
from scraper import run_pipeline
from test_agency_config import setup_repo, write
from test_scraper import NEW_LISTING_PAGE, PROJECT_PAGE


class MilestoneWorkflowTests(unittest.TestCase):
    def test_milestone_only_update_marks_public_change_and_backs_up_pins(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / 'repo'
            stage = Path(directory) / 'stage'
            root.mkdir()
            agency = setup_repo(root, ('a',))['agencies'][0]
            listing = agency['scraper']['discoverySources'][0]['listingUrl']
            pages = {listing: NEW_LISTING_PAGE, 'https://camp-fire.jp/projects/300/view': PROJECT_PAGE}
            report = run_pipeline('a', root, stage, fetch_text=pages.__getitem__)
            apply_update.apply_staged_files(report, stage, 'a', root, 'first', '1', '1')
            snapshot = root / agency['databasePath']
            records = read_json(snapshot)
            records[0]['finalGoalYen'] = 200000
            write(snapshot, records)
            old_revision = revision([[100000, '元の内容']])
            manifest = root / 'src/lib/data/agencies/a/milestone-revisions.json'
            write(manifest, {'schemaVersion': 1, 'agencyId': 'a', 'revisions': {'300': old_revision}})
            write(root / 'scrape_data/reviewed-milestones/a.json', {
                'schemaVersion': 1, 'agencyId': 'a', 'projects': [{
                    'projectId': '300', 'reviewed': True, 'finalGoalThousandYen': 200,
                    'milestones': [{'amountThousandYen': 100, 'unlock': '更新した内容'}]}]})
            for command in (['git', 'init', '--initial-branch=main'],
                            ['git', 'config', 'user.name', 'test'],
                            ['git', 'config', 'user.email', 'test@example.com'],
                            ['git', 'add', '.'], ['git', 'commit', '-m', 'initial']):
                subprocess.run(command, cwd=root, check=True, capture_output=True)
            report = run_pipeline('a', root, stage, fetch_text=pages.__getitem__)
            self.assertFalse(report['databaseChanged'])
            (stage / 'candidate_progress.json').write_bytes((root / agency['progressPath']).read_bytes())
            report['progressChanged'] = False
            write(stage / 'run_report.json', report)
            output = Path(directory) / 'github-output'
            db = sqlite3.connect(':memory:')
            self.addCleanup(db.close)
            db.row_factory = sqlite3.Row
            db.executescript((Path(__file__).parent / 'milestones.sql').read_text(encoding='utf-8'))
            db.execute('INSERT INTO milestones VALUES (?,?,?,?,?,?)', ('a', '300', old_revision, 1, 100, '元の内容'))
            def d1(sql, params, token):
                cursor = db.execute(sql, params)
                return [dict(row) for row in cursor.fetchall()] if cursor.description else []
            real_apply = reviewed_milestone_updates.apply_reviewed
            args = ['apply_update.py', '--agency', 'a', '--repo-root', str(root),
                    '--output-dir', str(stage), '--publish', '--github-output', str(output)]
            with patch.object(sys, 'argv', args), \
                 patch.dict(os.environ, {'CLOUDFLARE_D1_READ_TOKEN': 'r', 'CLOUDFLARE_D1_WRITE_TOKEN': 'w'}), \
                 patch.object(reviewed_milestone_updates, 'apply_reviewed',
                              side_effect=lambda agency_id, repo: real_apply(agency_id, repo, d1)), \
                 patch.object(apply_update, 'commit_and_push', return_value='test-commit') as publish:
                self.assertEqual(apply_update.main(), 0)
            result = output.read_text(encoding='utf-8')
            self.assertIn('public_data_changed=true', result)
            self.assertIn('progress_changed=false', result)
            self.assertIn('commit_sha=test-commit', result)
            self.assertEqual(read_json(snapshot)[0]['finalGoalYen'], 200000)
            self.assertNotEqual(read_json(manifest)['revisions']['300'], old_revision)
            self.assertTrue(list((root / agency['backupRoot']).glob('*.milestones.json')))
            self.assertTrue(publish.called)


if __name__ == '__main__':
    unittest.main()
