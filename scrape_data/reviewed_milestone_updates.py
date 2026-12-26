"""Apply explicitly reviewed milestones to D1 and the matching local release."""
import json
import os
import re
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

from agency_config import read_json, resolve_agency
from migrate_milestones import normalize, revision


def query(sql, params, token):
    url = (f"https://api.cloudflare.com/client/v4/accounts/{os.environ['CLOUDFLARE_ACCOUNT_ID']}"
           f"/d1/database/{os.environ['CLOUDFLARE_D1_DATABASE_ID']}/query")
    request = urllib.request.Request(
        url, data=json.dumps({'sql': sql, 'params': params}, ensure_ascii=False).encode('utf-8'),
        headers={'Authorization': 'Bearer ' + token, 'Content-Type': 'application/json'})
    with urllib.request.urlopen(request, timeout=30) as response:
        result = json.load(response)
    if not result.get('success') or not result['result'][0].get('success'):
        raise ValueError('D1 query failed')
    return result['result'][0]['results']


def apply_reviewed(agency_id, root, query_d1=query):
    """Apply the reviewed file for one agency, or leave everything unchanged if absent."""
    root = Path(root)
    approved_path = root / 'scrape_data' / 'reviewed-milestones' / f'{agency_id}.json'
    if not approved_path.exists():
        return []
    agency = resolve_agency(agency_id, root)
    approved = read_json(approved_path)
    if approved.get('schemaVersion') != 1 or approved.get('agencyId') != agency_id or not isinstance(approved.get('projects'), list):
        raise ValueError('Invalid reviewed milestone file')
    database_path = root / agency['databasePath']
    metadata_path = root / agency['metadataPath']
    manifest_path = root / 'src/lib/data/agencies' / agency_id / 'milestone-revisions.json'
    records = read_json(database_path)
    by_id = {row['url'].split('/')[4]: row for row in records}
    manifest = read_json(manifest_path)
    if manifest.get('schemaVersion') != 1 or manifest.get('agencyId') != agency_id:
        raise ValueError('Invalid milestone manifest')
    pins = manifest['revisions']
    changes, seen = [], set()
    for project in approved['projects']:
        pid = project.get('projectId', '')
        if not isinstance(pid, str) or not re.fullmatch(r'[1-9][0-9]*', pid) or pid not in by_id or pid in seen:
            raise ValueError(f'Invalid, duplicate or unknown project: {pid}')
        seen.add(pid)
        if project.get('reviewed') is not True:
            raise ValueError(f'{pid}: explicit review required')
        goal, pairs = normalize(project)
        if goal is None or not pairs:
            raise ValueError(f'{pid}: a reviewed goal and milestones are required')
        rev = revision(pairs)
        if pins.get(pid) != rev or by_id[pid].get('finalGoalYen') != goal:
            changes.append((pid, goal, pairs, rev))
    if not changes:
        return []

    writer = os.environ['CLOUDFLARE_D1_WRITE_TOKEN']
    reader = os.environ['CLOUDFLARE_D1_READ_TOKEN']
    for pid, goal, pairs, rev in changes:
        rows = [(agency_id, pid, rev, i, amount / 1000, text)
                for i, (amount, text) in enumerate(pairs, 1)]
        for offset in range(0, len(rows), 16):
            batch = rows[offset:offset + 16]
            sql = ('INSERT INTO milestones (agency_id,project_id,revision,position,amount_thousand_yen,unlock) VALUES ' +
                   ','.join(['(?,?,?,?,?,?)'] * len(batch)) +
                   ' ON CONFLICT (agency_id,project_id,revision,position) DO NOTHING')
            query_d1(sql, [value for row in batch for value in row], writer)
        result = query_d1('SELECT position,amount_thousand_yen,unlock FROM milestones '
                          'WHERE agency_id=? AND project_id=? AND revision=? ORDER BY position',
                          [agency_id, pid, rev], reader)
        actual = [(item['position'], item['amount_thousand_yen'], item['unlock']) for item in result]
        if actual != [(r[3], r[4], r[5]) for r in rows]:
            raise ValueError(f'{pid}: D1 revision differs from reviewed data')

    files = {}
    for pid, goal, pairs, rev in changes:
        by_id[pid]['finalGoalYen'] = goal
        pins[pid] = rev
        path = root / 'static/details' / agency_id / f'{pid}.{rev}.json'
        files[path] = {'schemaVersion': 1, 'agencyId': agency_id, 'projectId': pid,
                       'milestones': [{'amountThousandYen': amount / 1000, 'unlock': text}
                                      for amount, text in pairs]}
    meta = read_json(metadata_path)
    meta['updatedAt'] = datetime.now(timezone.utc).isoformat(timespec='seconds').replace('+00:00', 'Z')
    files.update({database_path: records, metadata_path: meta, manifest_path: manifest})
    originals = {path: path.read_bytes() if path.exists() else None for path in files}
    try:
        for path, value in files.items():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    except Exception:
        for path, previous in originals.items():
            if previous is None:
                path.unlink(missing_ok=True)
            else:
                path.write_bytes(previous)
        raise
    return [str(path) for path in files]
