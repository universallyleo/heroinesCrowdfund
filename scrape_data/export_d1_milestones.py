"""Export the exact milestone revisions pinned by the checked-out snapshots."""
import json
import re
import shutil
import tempfile
from pathlib import Path

from agency_config import REGISTRY_PATH, read_json, resolve_agency, validate_records
from migrate_milestones import revision, yen
from reviewed_milestone_updates import query

ROOT = Path(__file__).resolve().parent.parent


def export_details(root, destination, query_d1):
    root, destination = Path(root), Path(destination)
    registry = read_json(root / REGISTRY_PATH)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=destination.parent) as temporary:
        staged = Path(temporary) / 'details'
        staged.mkdir()
        for item in registry['agencies']:
            agency = resolve_agency(item['id'], root)
            agency_id = agency['id']
            records = read_json(root / agency['databasePath'])
            validate_records(records)
            goals = {row['url'].split('/')[4]: row.get('finalGoalYen') for row in records}
            manifest = read_json(root / 'src/lib/data/agencies' / agency_id / 'milestone-revisions.json')
            if manifest.get('schemaVersion') != 1 or manifest.get('agencyId') != agency_id or not isinstance(manifest.get('revisions'), dict):
                raise ValueError(f'{agency_id}: invalid manifest')
            pins = manifest['revisions']
            for pid, rev in pins.items():
                if (not re.fullmatch(r'[1-9][0-9]*', pid) or pid not in goals or
                        not isinstance(rev, str) or not re.fullmatch(r'[a-f0-9]{64}', rev)):
                    raise ValueError(f'{agency_id}/{pid}: invalid or unowned revision')
            entries = sorted(pins.items())
            generated = 0
            for offset in range(0, len(entries), 40):
                batch = entries[offset:offset + 40]
                values = ','.join(['(?,?)'] * len(batch))
                sql = ('WITH wanted(project_id, revision) AS (VALUES ' + values + ') '
                       'SELECT m.project_id,m.revision,m.position,m.amount_thousand_yen,m.unlock '
                       'FROM milestones AS m JOIN wanted AS w '
                       'ON m.project_id=w.project_id AND m.revision=w.revision '
                       'WHERE m.agency_id=? ORDER BY m.project_id,m.position')
                params = [value for pair in batch for value in pair] + [agency_id]
                rows = query_d1(sql, params)
                groups = {pid: [] for pid, _ in batch}
                for row in rows:
                    pid = row['project_id']
                    if pid not in groups or row['revision'] != pins[pid]:
                        raise ValueError(f'{agency_id}/{pid}: unexpected revision')
                    groups[pid].append(row)
                for pid, rev in batch:
                    items = groups[pid]
                    if not items:
                        raise ValueError(f'{agency_id}/{pid}: missing milestone revision')
                    pairs = []
                    for index, row in enumerate(items, 1):
                        text = row['unlock']
                        if row['position'] != index or not isinstance(text, str) or not text.strip():
                            raise ValueError(f'{agency_id}/{pid}: invalid milestone row')
                        pairs.append([yen(row['amount_thousand_yen']), text])
                    if revision(pairs) != rev or any(b[0] <= a[0] for a, b in zip(pairs, pairs[1:])):
                        raise ValueError(f'{agency_id}/{pid}: corrupt milestone revision')
                    goal = goals[pid]
                    if goal is not None and (type(goal) is not int or goal <= 0 or pairs[-1][0] > goal):
                        raise ValueError(f'{agency_id}/{pid}: inconsistent final goal')
                    target = staged / agency_id / f'{pid}.{rev}.json'
                    target.parent.mkdir(parents=True, exist_ok=True)
                    payload = {'schemaVersion': 1, 'agencyId': agency_id, 'projectId': pid,
                               'milestones': [{'amountThousandYen': row['amount_thousand_yen'], 'unlock': row['unlock']}
                                              for row in items]}
                    target.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
                    generated += 1
            print(f'{agency_id}: exported {generated} milestone files', flush=True)
        # The destination is inside the disposable Pages build output.
        if destination.exists():
            shutil.rmtree(destination)
        shutil.move(staged, destination)


def main():
    import os
    token = os.environ['CLOUDFLARE_D1_READ_TOKEN']
    export_details(ROOT, ROOT / 'build/details', lambda sql, params: query(sql, params, token))


if __name__ == '__main__':
    main()
