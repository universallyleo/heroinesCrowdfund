"""Back up and restore milestone rows without deleting or overwriting D1 data."""
import argparse
import hashlib
import json
import os
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path

from migrate_milestones import yen
from reviewed_milestone_updates import query

COLUMNS = ('agency_id', 'project_id', 'revision', 'position', 'amount_thousand_yen', 'unlock')


def checksum(rows):
    return hashlib.sha256(json.dumps(rows, ensure_ascii=False, separators=(',', ':')).encode()).hexdigest()


def validate(rows):
    if not isinstance(rows, list):
        raise ValueError('Invalid backup rows')
    previous = None
    for row in rows:
        if not isinstance(row, dict) or set(row) != set(COLUMNS):
            raise ValueError('Invalid backup row')
        agency, project, rev, pos, amount, text = (row[k] for k in COLUMNS)
        if (not isinstance(agency, str) or not re.fullmatch(r'[a-z][a-z0-9_]*', agency) or
                not isinstance(project, str) or not re.fullmatch(r'[1-9][0-9]*', project) or
                not isinstance(rev, str) or not re.fullmatch(r'[a-f0-9]{64}', rev) or
                type(pos) is not int or pos < 1 or type(amount) not in (int, float) or
                not isinstance(text, str) or not text.strip()):
            raise ValueError('Invalid backup row contents')
        yen(amount)
        key = (agency, project, rev, pos)
        if previous is not None and key <= previous:
            raise ValueError('Backup rows are duplicated or out of order')
        previous = key


def backup(path, query_d1, commit):
    rows, offset = [], 0
    initial = query_d1('SELECT COUNT(*) AS count FROM milestones', [])[0]['count']
    while True:
        batch = query_d1('SELECT agency_id,project_id,revision,position,amount_thousand_yen,unlock '
                         'FROM milestones ORDER BY agency_id,project_id,revision,position LIMIT 500 OFFSET ?',
                         [offset])
        rows.extend(batch)
        if len(batch) < 500:
            break
        offset += len(batch)
    validate(rows)
    final = query_d1('SELECT COUNT(*) AS count FROM milestones', [])[0]['count']
    if len(rows) != initial or final != initial:
        raise ValueError('D1 changed during backup')
    result = {'schemaVersion': 1, 'createdAt': datetime.now(timezone.utc).isoformat(),
              'gitCommit': commit, 'rowCount': len(rows), 'sha256': checksum(rows), 'rows': rows}
    Path(path).write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(f'Backed up {len(rows)} milestone rows at Git revision {commit}.', flush=True)


def restore(path, read_d1, write_d1):
    data = json.loads(Path(path).read_text(encoding='utf-8'))
    rows = data['rows']
    validate(rows)
    if data.get('schemaVersion') != 1 or data.get('rowCount') != len(rows) or data.get('sha256') != checksum(rows):
        raise ValueError('Backup checksum or count mismatch')
    def check_chunk(chunk, require_all):
        values = ','.join(['(?,?,?,?)'] * len(chunk))
        sql = ('WITH wanted(agency_id,project_id,revision,position) AS (VALUES ' + values + ') '
               'SELECT m.agency_id,m.project_id,m.revision,m.position,m.amount_thousand_yen,m.unlock '
               'FROM milestones m JOIN wanted w ON m.agency_id=w.agency_id AND '
               'm.project_id=w.project_id AND m.revision=w.revision AND m.position=w.position '
               'ORDER BY m.agency_id,m.project_id,m.revision,m.position')
        found = read_d1(sql, [row[k] for row in chunk for k in COLUMNS[:4]])
        expected = {tuple(row[k] for k in COLUMNS[:4]): row for row in chunk}
        if any(expected.get(tuple(row[k] for k in COLUMNS[:4])) != row for row in found):
            raise ValueError('D1 contains conflicting rows; restore to a clean database instead')
        if require_all and len(found) != len(chunk):
            raise ValueError('Restored D1 rows failed verification')

    # Check every existing key first. Never replace a conflicting revision.
    for start in range(0, len(rows), 16):
        check_chunk(rows[start:start + 16], False)
    for start in range(0, len(rows), 16):
        chunk = rows[start:start + 16]
        sql = ('INSERT INTO milestones (agency_id,project_id,revision,position,amount_thousand_yen,unlock) VALUES ' +
               ','.join(['(?,?,?,?,?,?)'] * len(chunk)) +
               ' ON CONFLICT (agency_id,project_id,revision,position) DO NOTHING')
        write_d1(sql, [row[k] for row in chunk for k in COLUMNS])
    for start in range(0, len(rows), 16):
        check_chunk(rows[start:start + 16], True)
    print(f"Restored and verified {len(rows)} rows. Backup Git revision: {data['gitCommit']}", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['backup', 'restore'])
    parser.add_argument('file', type=Path)
    args = parser.parse_args()
    read = lambda sql, params: query(sql, params, os.environ['CLOUDFLARE_D1_READ_TOKEN'])
    if args.action == 'backup':
        commit = subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip()
        backup(args.file, read, commit)
    else:
        write = lambda sql, params: query(sql, params, os.environ['CLOUDFLARE_D1_WRITE_TOKEN'])
        restore(args.file, read, write)


if __name__ == '__main__':
    main()
