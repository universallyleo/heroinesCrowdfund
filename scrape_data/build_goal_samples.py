#!/usr/bin/env python3
"""Build feature-branch display samples from unambiguous, unreviewed candidates.

These files are a preview overlay only; they do not modify the agency snapshots.
"""
import json
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INPUT = ROOT / 'scrape_data/milestone-research'
OUTPUT = ROOT / 'src/lib/data/goal-samples'
GENERAL_WARNING = 'Review every amount and description against the project page before use.'


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    review = ['# 最終目標額の抽出結果', '',
              '金額や見出しに関する警告を集計します。達成内容の確認は別途行います。',
              '確認済み修正は [reviewed-corrections.json](reviewed-corrections.json) に保存しています。', '']
    for agency in ('heroines', 'madsink'):
        source = INPUT / f'{agency}.json'
        if not source.exists():
            continue
        data = json.loads(source.read_text(encoding='utf-8'))
        goals = {}
        unresolved = []
        excluded = []
        confirmed = []
        for project in data['projects']:
            amount = project.get('finalGoalThousandYen')
            warnings = [w for w in project.get('warnings', []) if w != GENERAL_WARNING]
            if project.get('fetchStatus') == 'failed' and agency == 'heroines' and project['projectId'] in ('979262', '956389'):
                excluded.append(project)
                continue
            if warnings and project.get('userConfirmedFinalGoal') and all(
                    w.startswith('Milestone section inferred') for w in warnings):
                confirmed.append(project)
                warnings = []
            if (project.get('fetchStatus') != 'ok' or amount is None or
                not project.get('finalGoalSourceText') or warnings):
                unresolved.append(project)
                continue
            yen = Decimal(str(amount)) * 1000
            if yen > 0 and yen == yen.to_integral_value():
                goals[project['projectId']] = int(yen)
        (OUTPUT / f'{agency}.json').write_text(
            json.dumps(goals, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        print(f'{agency}: {len(goals)} preview goals')
        review.extend([f'## {agency}（目標額 {len(goals)} 件、要確認 {len(unresolved)} 件）', ''])
        for project in excluded:
            review.append(f"- [{project['projectId']}]({project['sourceUrl']}) はページ削除のため移行対象外。目標額は不明。")
        for project in confirmed:
            review.append(f"- [{project['projectId']}]({project['sourceUrl']}) は見出しが異なるため目標額を確認済み（{project['finalGoalThousandYen']:,} 千円）。")
        if unresolved:
            review.extend(['', '### 要確認', ''])
        for project in unresolved:
            notes = [w for w in project.get('warnings', []) if w != GENERAL_WARNING]
            if project.get('fetchStatus') != 'ok':
                notes.append('ページ取得失敗: ' + project.get('error', '不明'))
            if project.get('finalGoalThousandYen') is not None:
                label = 'ユーザー確認済みの目標額' if project.get('userConfirmedFinalGoal') else '未確認の目標候補'
                notes.append(f"{label}: {project['finalGoalThousandYen']}千円")
            review.append(f"- [{project['projectId']}]({project['sourceUrl']}): " + '; '.join(notes))
            source_lines = project.get('unparsedLines') or project.get('sourceLines') or project.get('unclassifiedCurrencyLines') or []
            if source_lines:
                text = source_lines[-1].replace('\n', ' ').replace('`', "'")
                review.append(f'  - 原文の一部: `{text[:250]}`')
        review.append('')
    (INPUT / 'review-needed.md').write_text('\n'.join(review).rstrip() + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
