"""Build a local SQLite preview, agency snapshots and static milestone files."""
import argparse
import hashlib
import json
import sqlite3
import sys
from contextlib import closing
from decimal import Decimal
from pathlib import Path

from agency_config import REGISTRY_PATH, read_json, resolve_agency, validate_records
from build_goal_samples import GENERAL_WARNING

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent


def write_json(path, data):
    content = (json.dumps(data, ensure_ascii=False, indent=2) + '\n').encode()
    if path.exists() and path.read_bytes() == content:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix('.tmp')
    tmp.write_bytes(content)
    tmp.replace(path)


def yen(thousands):
    amount = Decimal(str(thousands)) * 1000
    if not 0 < amount <= 9007199254740991 or amount != int(amount):
        raise ValueError(f'invalid amount in thousand yen: {thousands}')
    return int(amount)


def revision(pairs):
    payload = json.dumps(pairs, ensure_ascii=False, separators=(',', ':'))
    return hashlib.sha256(payload.encode()).hexdigest()


def normalize(project):
    goal = project.get('finalGoalThousandYen')
    goal = yen(goal) if goal is not None else None
    pairs = []
    for item in project['milestones']:
        amount, text = yen(item['amountThousandYen']), item['unlock']
        if not isinstance(text, str) or not text.strip() or (goal and amount > goal):
            raise ValueError(f'empty unlock or threshold above goal at {amount} yen')
        if pairs and amount < pairs[-1][0]:
            raise ValueError('thresholds out of order')
        if pairs and amount == pairs[-1][0]:
            pairs[-1][1] += ' + ' + text
        else:
            pairs.append([amount, text])
    return goal, pairs


def migrate(db, agency, records, candidates, pins):
    if candidates['agencyId'] != agency:
        raise ValueError('candidate agency mismatch')
    by_id = {row['url'].split('/')[4]: row for row in records}
    seen = set()
    for project in candidates['projects']:
        pid = project['projectId']
        if pid not in by_id or pid in seen:
            raise ValueError(f'{agency}/{pid}: unknown or duplicate project')
        seen.add(pid)
        if project.get('fetchStatus') == 'failed':
            print(f'{agency}/{pid}: page unavailable, skipped', file=sys.stderr)
            continue
        warnings = [w for w in project.get('warnings', []) if w != GENERAL_WARNING]
        if warnings and not (project.get('userConfirmedFinalGoal') and
                             all(w.startswith('Milestone section inferred') for w in warnings)):
            print(f"{agency}/{pid}: skipped: {' '.join(warnings)}", file=sys.stderr)
            continue
        try:
            goal, pairs = normalize(project)
        except (ValueError, ArithmeticError, KeyError, TypeError) as exc:
            raise ValueError(f'{agency}/{pid}: {exc}') from exc
        if goal is None:
            print(f'{agency}/{pid}: no final goal, keeping previous value', file=sys.stderr)
        else:
            by_id[pid]['finalGoalYen'] = goal
        if not pairs:
            print(f'{agency}/{pid}: no milestones, keeping previous list', file=sys.stderr)
            continue
        rev = revision(pairs)
        if pins.get(pid) == rev:
            continue
        db.executemany(
            'INSERT INTO milestones (agency_id, project_id, revision, position, amount_thousand_yen, unlock) '
            'VALUES (?, ?, ?, ?, ?, ?) ON CONFLICT (agency_id, project_id, revision, position) DO NOTHING',
            ((agency, pid, rev, pos, str(Decimal(amount) / 1000), text)
             for pos, (amount, text) in enumerate(pairs, 1)))
        pins[pid] = rev


def export(db, agency, records, pins, output):
    goals = {r['url'].split('/')[4]: r['finalGoalYen'] for r in records}
    total = 0
    for pid, rev in pins.items():
        if pid not in goals:
            raise ValueError(f'{agency}/{pid}: revision outside snapshot')
        rows = db.execute(
            'SELECT position, amount_thousand_yen, unlock FROM milestones '
            'WHERE agency_id = ? AND project_id = ? AND revision = ? ORDER BY position',
            (agency, pid, rev)).fetchall()
        pairs = [[yen(amount), text] for _, amount, text in rows]
        if not rows or any(pos != i for i, (pos, _, _) in enumerate(rows, 1)) or revision(pairs) != rev:
            raise ValueError(f'{agency}/{pid}: missing or corrupt revision {rev}')
        if goals[pid] and pairs[-1][0] > goals[pid]:
            raise ValueError(f'{agency}/{pid}: milestone above goal')
        write_json(output / 'details' / agency / f'{pid}.{rev}.json', {
            'schemaVersion': 1, 'agencyId': agency, 'projectId': pid,
            'milestones': [{'amountThousandYen': amount, 'unlock': text} for _, amount, text in rows],
        })
        total += len(rows)
    print(f'{agency}: {len(records)} projects, {sum(v is not None for v in goals.values())} goals, '
          f'{len(pins)} lists, {total} milestones')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', type=Path, default=HERE / 'milestone-local')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--stage', type=Path, help='Apply one scraper output directory to the local preview')
    mode.add_argument('--export-only', action='store_true', help='Recreate detail files from local pins and SQLite')
    args = parser.parse_args()
    output = args.output_dir
    database = output / 'milestones.sqlite'
    fresh = not database.exists()
    if args.export_only and fresh:
        raise ValueError('Run the migration before exporting')
    output.mkdir(parents=True, exist_ok=True)
    if args.stage:
        staged = read_json(args.stage / 'candidate_milestones.json')
        agencies = [resolve_agency(staged['agencyId'], ROOT)]
    else:
        agencies = read_json(ROOT / REGISTRY_PATH)['agencies']

    print(f'Local preview only (includes unreviewed candidates): {output}', flush=True)
    with closing(sqlite3.connect(database)) as db:
        if not args.export_only:
            db.executescript((HERE / 'milestones.sql').read_text(encoding='utf-8'))
        for config in agencies:
            agency = config['id']
            snapshot = output / agency / 'projects.json'
            manifest = output / agency / 'milestone-revisions.json'
            if args.export_only and not snapshot.exists() and not manifest.exists():
                continue  # A fresh --stage directory can contain just one agency.
            state = read_json(manifest) if not fresh and manifest.exists() else {
                'schemaVersion': 1, 'agencyId': agency, 'revisions': {}}
            if state['agencyId'] != agency or state['schemaVersion'] != 1:
                raise ValueError(f'Invalid manifest: {manifest}')
            pins = state['revisions']
            if args.export_only:
                if not manifest.exists():
                    raise ValueError(f'Missing manifest: {manifest}')
                records = read_json(snapshot)
            else:
                source = args.stage / 'candidate_database.json' if args.stage else ROOT / config['databasePath']
                records = read_json(source)
                validate_records(records)
                previous = {r['url']: r.get('finalGoalYen') for r in read_json(snapshot)} if snapshot.exists() else {}
                for row in records:
                    if row.get('finalGoalYen') is None:
                        row['finalGoalYen'] = previous.get(row['url'])
                if not args.stage or fresh or not manifest.exists():
                    history = HERE / 'milestone-research' / f'{agency}.json'
                    migrate(db, agency, records, read_json(history), pins)
                if args.stage:
                    migrate(db, agency, records, staged, pins)
            export(db, agency, records, pins, output)
            if not args.export_only:
                db.commit()
                write_json(snapshot, records)
                write_json(manifest, state)


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, KeyError, sqlite3.Error) as error:
        sys.exit(f'Migration failed: {error}')
