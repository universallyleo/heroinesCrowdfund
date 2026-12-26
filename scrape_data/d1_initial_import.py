"""Import the reviewed initial milestones into D1 and verify static exports."""
import hashlib
import json
import os
import sqlite3
import tempfile
import urllib.request
from pathlib import Path

from migrate_milestones import export, read_json

ROOT = Path(__file__).resolve().parent
PREVIEW = ROOT / 'milestone-local'
EXPECTED = {
    'heroines': '92f43fbbd8a5386ac80111171503c733b9e8b86e61cbf826285882029ef35b5a',
    'madsink': '493344f7291d757e63983ce25da6b996f1fe5ef0c4e722033359d95a455c676e',
}
URL = ('https://api.cloudflare.com/client/v4/accounts/' + os.environ['CLOUDFLARE_ACCOUNT_ID']
       + '/d1/database/' + os.environ['CLOUDFLARE_D1_DATABASE_ID'] + '/query')


def query(sql, params, token):
    request = urllib.request.Request(
        URL, data=json.dumps({'sql': sql, 'params': params}, ensure_ascii=False).encode(),
        headers={'Authorization': 'Bearer ' + token, 'Content-Type': 'application/json'})
    with urllib.request.urlopen(request, timeout=30) as response:
        result = json.load(response)
    if not result.get('success') or not result['result'][0].get('success'):
        raise ValueError('D1 query failed')
    return result['result'][0]['results']


def main():
    reader = os.environ['CLOUDFLARE_D1_READ_TOKEN']
    writer = os.environ['CLOUDFLARE_D1_WRITE_TOKEN']
    expected_rows = []
    for agency, expected_digest in EXPECTED.items():
        snapshot = read_json(PREVIEW / agency / 'projects.json')
        pins = read_json(PREVIEW / agency / 'milestone-revisions.json')['revisions']
        goals = {r['url'].split('/')[4]: r['finalGoalYen'] for r in snapshot}
        entries = [[pid, goals[pid], pins[pid]] for pid in sorted(pins)]
        digest = hashlib.sha256(json.dumps(entries, separators=(',', ':')).encode()).hexdigest()
        if digest != expected_digest:
            raise ValueError(f'{agency}: reviewed revision manifest mismatch')
        with sqlite3.connect(PREVIEW / 'milestones.sqlite') as db:
            for pid, rev in pins.items():
                rows = db.execute('SELECT agency_id, project_id, revision, position, amount_thousand_yen, unlock '
                                  'FROM milestones WHERE agency_id=? AND project_id=? AND revision=? ORDER BY position',
                                  (agency, pid, rev)).fetchall()
                expected_rows.extend(rows)
    if len(expected_rows) != 2892:
        raise ValueError('Unexpected initial milestone count')
    sql = ('INSERT INTO milestones (agency_id,project_id,revision,position,amount_thousand_yen,unlock) VALUES ')
    for index in range(0, len(expected_rows), 16):
        chunk = expected_rows[index:index + 16]
        query(sql + ','.join(['(?,?,?,?,?,?)'] * len(chunk)) +
              ' ON CONFLICT (agency_id,project_id,revision,position) DO NOTHING',
              [value for row in chunk for value in row], writer)
    print(f'Inserted or previously present: {len(expected_rows)} rows', flush=True)
    with tempfile.TemporaryDirectory() as temp:
        with sqlite3.connect(':memory:') as local:
            local.executescript((ROOT / 'milestones.sql').read_text(encoding='utf8'))
            for agency in EXPECTED:
                actual = query('SELECT agency_id,project_id,revision,position,amount_thousand_yen,unlock '
                               'FROM milestones WHERE agency_id=? ORDER BY project_id,revision,position', [agency], reader)
                rows = [tuple(row[k] for k in ('agency_id', 'project_id', 'revision', 'position',
                                               'amount_thousand_yen', 'unlock')) for row in actual]
                want = sorted((r for r in expected_rows if r[0] == agency), key=lambda r: (r[1], r[2], r[3]))
                if rows != want:
                    raise ValueError(f'{agency}: D1 rows do not match reviewed local data')
                local.executemany('INSERT INTO milestones VALUES (?,?,?,?,?,?)', rows)
                snapshot = read_json(PREVIEW / agency / 'projects.json')
                pins = read_json(PREVIEW / agency / 'milestone-revisions.json')['revisions']
                export(local, agency, snapshot, pins, Path(temp))
                for pid, rev in pins.items():
                    name = Path('details') / agency / f'{pid}.{rev}.json'
                    if (Path(temp) / name).read_bytes() != (PREVIEW / name).read_bytes():
                        raise ValueError(f'{agency}/{pid}: export mismatch')
        print('All 365 D1 exports match the local reviewed files byte for byte.', flush=True)


if __name__ == '__main__':
    main()
