#!/usr/bin/env python3
"""Collect existing projects' milestone candidates separately from published snapshots.

Cached HTML is temporary. JSON output is resumable, review-only and never auto-applied.
"""
import argparse
import json
import re
import tempfile
import time
from pathlib import Path

from milestones import parse_candidates
from scraper import HttpFetcher, ScrapeError

ROOT = Path(__file__).resolve().parents[1]
SOURCES = {
    'heroines': ROOT / 'src/lib/data/heroinesCF.json',
    'madsink': ROOT / 'src/lib/data/agencies/madsink/projects.json',
}
OUTPUT = ROOT / 'scrape_data/milestone-research'
CACHE = Path(tempfile.gettempdir()) / 'heroines-crowdfund-milestone-cache'
REVIEWED = OUTPUT / 'reviewed-corrections.json'


def apply_confirmations(result, corrections):
    """Insert explicit user confirmations without guessing at malformed source amounts."""
    unresolved = result.get('unparsedLines', [])
    for correction in corrections.get(result['projectId'], []):
        if correction.get('kind') == 'finalUnlockNote':
            note = correction['sourceLine']
            last = result['milestones'][-1] if result['milestones'] else None
            if (not last or last['amountThousandYen'] != correction['amountThousandYen']
                    or result['finalGoalThousandYen'] != last['amountThousandYen']
                    or not any(a['text'] == note for a in result.get('annotations', []))):
                result['warnings'].append('Confirmed final unlock note no longer matches the source.')
                continue
            last['unlock'] += '\n' + note
            result.setdefault('reviewedCorrections', []).append(correction)
            continue
        if correction.get('kind') == 'finalGoal':
            if correction['sourceLine'] not in result.get('sourceLines', []):
                continue
            previous_source = result.get('finalGoalSourceText')
            if previous_source and previous_source != correction['sourceLine']:
                result['reportedClosingSourceText'] = previous_source
            result['finalGoalSourceText'] = correction['sourceLine']
            result['finalGoalThousandYen'] = correction['amountThousandYen']
            result['finalGoalReason'] = 'user_confirmed_conflicting_goal'
            if not result.get('reportedClosingSourceText'):
                result['finalGoalReason'] = 'user_confirmed_goal'
            result['userConfirmedFinalGoal'] = True
            result['warnings'] = [warning for warning in result['warnings'] if not warning.startswith('Closing threshold differs')]
            result.setdefault('reviewedCorrections', []).append(correction)
            continue
        if correction['sourceLine'] not in unresolved:
            continue
        if correction.get('kind') == 'closing':
            result['finalGoalThousandYen'] = correction['amountThousandYen']
            result['finalGoalSourceText'] = correction['sourceLine']
            result['finalGoalReason'] = 'user_confirmed_closing_amount'
            result['warnings'] = [warning for warning in result['warnings'] if not warning.startswith('No recognized closing threshold')]
        else:
            result['milestones'].append({
                'amountThousandYen': correction['amountThousandYen'],
                'unlock': correction['unlock'],
            })
            result['milestones'].sort(key=lambda item: item['amountThousandYen'])
        unresolved.remove(correction['sourceLine'])
        result.setdefault('reviewedCorrections', []).append(correction)
    if not unresolved and 'unparsedLines' in result:
        del result['unparsedLines']
        result['warnings'] = [warning for warning in result['warnings']
                              if warning != 'An amount has ambiguous formatting; review the source text.']
    return result


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix('.tmp')
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    for attempt in range(10):
        try:
            tmp.replace(path)
            break
        except PermissionError:
            if attempt == 9:
                raise
            time.sleep(0.2)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--agency', choices=[*SOURCES, 'all'], default='all')
    parser.add_argument('--limit', type=int, default=0, help='Maximum new page fetches per run')
    parser.add_argument('--reparse', action='store_true', help='Reparse cached HTML without requests')
    args = parser.parse_args()
    confirmations = json.loads(REVIEWED.read_text(encoding='utf-8')) if REVIEWED.exists() else {}
    fetch = HttpFetcher()
    CACHE.mkdir(parents=True, exist_ok=True)
    fetched = 0
    for agency, source in SOURCES.items():
        if args.agency not in ('all', agency):
            continue
        rows = json.loads(source.read_text(encoding='utf-8'))
        output_path = OUTPUT / (agency + '.json')
        saved = json.loads(output_path.read_text(encoding='utf-8')) if output_path.exists() else {}
        by_id = {entry['projectId']: entry for entry in saved.get('projects', [])}
        for index, row in enumerate(rows, 1):
            project_id = re.search(r'/projects/(\d+)', row['url']).group(1)
            cache_path = CACHE / (project_id + '.html')
            if args.reparse and not cache_path.exists():
                continue
            if not args.reparse and project_id in by_id and by_id[project_id].get('fetchStatus') == 'ok':
                continue
            if cache_path.exists():
                html = cache_path.read_text(encoding='utf-8')
            elif args.limit and fetched >= args.limit:
                break
            else:
                try:
                    html = fetch(row['url'])
                    fetched += 1
                    cache_path.write_text(html, encoding='utf-8')
                except ScrapeError as exc:
                    fetched += 1
                    by_id[project_id] = {'projectId': project_id, 'sourceUrl': row['url'],
                                         'fetchStatus': 'failed', 'error': str(exc)}
                    write_json(output_path, {'agencyId': agency, 'projects': list(by_id.values())})
                    print(f'{agency}: {project_id} fetch failed: {exc}', flush=True)
                    continue
            result = apply_confirmations(parse_candidates(html, project_id), confirmations)
            by_id[project_id] = {**result, 'sourceUrl': row['url'], 'fetchStatus': 'ok'}
            write_json(output_path, {'agencyId': agency, 'projects': list(by_id.values())})
            if index % 10 == 0 or index == len(rows):
                print(f'{agency}: {index}/{len(rows)} processed', flush=True)
        write_json(output_path, {'agencyId': agency, 'projects': list(by_id.values())})
        print(f'{agency}: saved {len(by_id)}/{len(rows)}', flush=True)
        if args.limit and fetched >= args.limit:
            break


if __name__ == '__main__':
    main()
