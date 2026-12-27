"""Exercise D1 restore and reviewed updates in a disposable database."""
import json
import os
import shutil
import tempfile
import urllib.request
import uuid
from pathlib import Path

from agency_config import REGISTRY_PATH, read_json
from d1_backup import restore
from export_d1_milestones import ROOT, export_details
from reviewed_milestone_updates import apply_reviewed, query


def api(url, method, token, body=None):
    request = urllib.request.Request(
        url, method=method, data=json.dumps(body).encode() if body is not None else None,
        headers={'Authorization': 'Bearer ' + token, 'Content-Type': 'application/json'})
    with urllib.request.urlopen(request, timeout=30) as response:
        result = json.load(response)
    if not result.get('success'):
        raise ValueError('Cloudflare D1 operation failed')
    return result['result']


def main():
    account = os.environ['CLOUDFLARE_ACCOUNT_ID']
    production = os.environ['CLOUDFLARE_D1_DATABASE_ID']
    writer = os.environ['CLOUDFLARE_D1_WRITE_TOKEN']
    reader = os.environ['CLOUDFLARE_D1_READ_TOKEN']
    name = 'catalogue-rehearsal-' + uuid.uuid4().hex[:16]
    endpoint = f'https://api.cloudflare.com/client/v4/accounts/{account}/d1/database'
    created = api(endpoint, 'POST', writer, {'name': name})
    database_id = created['uuid']
    if database_id == production or created['name'] != name:
        raise ValueError('Unexpected rehearsal database identity')
    print(f'Created temporary D1 database {name} ({database_id}).', flush=True)
    try:
        os.environ['CLOUDFLARE_D1_DATABASE_ID'] = database_id
        read = lambda sql, params: query(sql, params, reader)
        write = lambda sql, params: query(sql, params, writer)
        write((ROOT / 'scrape_data/milestones.sql').read_text(encoding='utf-8'), [])
        restore(Path(os.environ['RUNNER_TEMP']) / 'd1-validation-backup.json', read, write)
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            registry = read_json(ROOT / REGISTRY_PATH)
            paths = [REGISTRY_PATH]
            for agency in registry['agencies']:
                paths.extend(Path(agency[key]) for key in ('databasePath', 'metadataPath', 'progressPath'))
                paths.append(Path('src/lib/data/agencies') / agency['id'] / 'milestone-revisions.json')
            for path in paths:
                (root / path).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT / path, root / path)
            reviewed = root / 'scrape_data/reviewed-milestones/heroines.json'
            reviewed.parent.mkdir(parents=True, exist_ok=True)
            reviewed.write_text(json.dumps({'schemaVersion': 1, 'agencyId': 'heroines', 'projects': [{
                'projectId': '988646', 'reviewed': True, 'finalGoalThousandYen': 4200,
                'milestones': [{'amountThousandYen': 100, 'unlock': '検証用データ'}]}]},
                ensure_ascii=False), encoding='utf-8')
            changed = apply_reviewed('heroines', root)
            if not changed or apply_reviewed('heroines', root):
                raise ValueError('Reviewed milestone update or no-op failed')
            export_details(root, root / 'export/details', read)
            pins = read_json(root / 'src/lib/data/agencies/heroines/milestone-revisions.json')['revisions']
            result = read_json(root / 'export/details/heroines' / f"988646.{pins['988646']}.json")
            if result['milestones'] != [{'amountThousandYen': 100, 'unlock': '検証用データ'}]:
                raise ValueError('Updated revision did not export correctly')
            print('D1 restore, reviewed update, repeat no-op and static export passed.', flush=True)
    finally:
        os.environ['CLOUDFLARE_D1_DATABASE_ID'] = production
        details = api(endpoint + '/' + database_id, 'GET', writer)
        if details['name'] != name or details['uuid'] != database_id or database_id == production:
            raise ValueError(f'Refusing cleanup for unexpected D1 database {database_id}')
        api(endpoint + '/' + database_id, 'DELETE', writer)
        print(f'Deleted temporary D1 database {name}.', flush=True)


if __name__ == '__main__':
    main()
