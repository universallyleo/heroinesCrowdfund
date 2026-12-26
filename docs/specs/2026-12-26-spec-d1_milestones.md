# D1 milestone schema

**Status** `spec` · **Feature** `d1_milestones` · Created and finalized 2026-12-26 in Japan

Storage design for the [approved project data architecture](2026-12-25-spec-project_data_architecture.md).
The [local migration and export script](../../scrape_data/migrate_milestones.py) runs
against SQLite. The [GitHub connection check](https://github.com/universallyleo/heroinesCrowdfund/actions/runs/51955386169)
verified access to the empty table in `idol-crowdfund`. The
[initial import](https://github.com/universallyleo/heroinesCrowdfund/actions/runs/51973203165)
stored 2,892 rows and verified all 365 static exports against the local files.
The feature-branch Pages workflow now exports pinned D1 revisions after the site build.
Its GitHub execution and production deployment remain pending.

## One database, one application table

Use one D1 database for all registered agencies. Store one row per threshold, in
the organizer's order. A correction creates a new version of the affected
project's list. Git records which version to publish for each project. This
allows a previous commit to rebuild its exact lists without copying every
agency's milestones for each change.

| Owner | Data |
| --- | --- |
| Agency snapshot in Git | Project details, rewards, reported funding and `finalGoalYen` in whole yen |
| D1 `milestones` | Reviewed, ordered unlocks in Japanese and thresholds in 千円, including older versions |
| Per-agency manifest in Git | Project ID → required list revision for this commit |
| Review files | Source lines, candidate data, warnings and corrections |
| GitHub Pages | Generated per-project detail files, loaded when 内訳 opens |

No project table or independent agency registry is needed in D1. The import
and export jobs validate ownership against [agencies.json](../../src/lib/data/agencies.json)
and the selected snapshot. Use the CAMPFIRE URL's decimal project ID, never
the table's row index. Store IDs as strings.

## SQL

Use [milestones.sql](../../scrape_data/milestones.sql) for the table definition.
The primary key is `(agency_id, project_id, revision, position)`.

The primary key covers the export lookup and ordering. No additional index
is needed for the planned queries. Positions are one-based and contiguous
within a revision. The importer and exporter check that rule across rows.
Before numbering or hashing, join the descriptions of equal thresholds in
source order with the literal separator ` + `. Leave the source files intact.
Flag decreasing amounts instead of sorting them.

Example after combining two descriptions for HEROINES project `943220`:

| position | amount_thousand_yen | unlock |
| ---: | ---: | --- |
| 6 | 2000 | オリジナルSE作成 + フラワースタンドアップグレード② |

Validate each reviewed amount with decimal arithmetic before binding. Require
a positive integer number of yen within the safe integer range. Store 700,000円
as `700` and 700,500円 as `700.5`. For fractional 千円, SQLite may use floating
point. Check the value read back against the exact input in whole yen before
publishing. Reject a lossy conversion. Do all comparisons and sums in whole yen.
Reject blank descriptions including Unicode whitespace. Preserve the accepted
Japanese text, punctuation and line breaks without translation.

## Version and publication

1. Start with the previous manifest. For a reviewed list, validate ownership,
   original order, amounts, text and consistency with the separately reviewed
   goal. A higher closing goal is valid. Flag a decreasing sequence or an
   unlock above a known goal for review. Never derive the goal from SQL `MAX`.
2. Compute `revision` as lowercase SHA-256 of the UTF-8 JSON array of ordered
   pairs `[[amountYen,unlock],...]`. Use whole-yen integers, literal Unicode,
   compact separators and no trailing newline. In Python use
   `json.dumps(pairs, ensure_ascii=False, separators=(',', ':'))`.
   Equal lists for different projects remain isolated by the composite key.
3. Skip unchanged lists. Insert new rows with bound parameters and
   `ON CONFLICT (agency_id, project_id, revision, position) DO NOTHING`.
   Read the entire revision back in position order and verify continuity,
   count, text, amounts and digest. A conflicting row fails verification.
   Never overwrite existing rows. Retry missing positions after interruption.
4. Only after verification, stage the manifest, matching snapshot and agency
   metadata in one Git commit. A D1 write and a Git commit are separate operations.
   Failed writes leave the previous manifest intact. Unreferenced rows cannot
   appear on the site. A dry run uses local staging only. A failed scrape,
   missing list or unreviewed candidate preserves any previous pin. Only an
   explicit reviewed withdrawal may remove one.
5. A milestone-only change updates the agency content date and triggers the
   Pages build. A goal-only correction changes the snapshot without duplicating
   milestones. No-op runs leave the content date, pins and deployment unchanged.

Proposed manifest path, registered per agency:
`src/lib/data/agencies/<agencyId>/milestone-revisions.json`.
Its JSON fields are `schemaVersion` (1), `agencyId` and `revisions`, an object
mapping each reviewed project ID to its full 64-character digest. Omit IDs
without a list. An empty list is never a substitute for an unavailable one.
The manifest is build input. The browser only needs the generated file references.

## Reads, export and recovery

```sql
SELECT position, amount_thousand_yen, unlock
FROM milestones
WHERE agency_id = ? AND project_id = ? AND revision = ?
ORDER BY position;
```

Use the manifest at the build commit, never a query for the newest rows.
For bulk export, join a bound `VALUES` list of up to 40 project/revision pairs
to one agency per query (81 parameters), ordered by project and position.
Insert at most 16 rows per statement (96 parameters). These sizes stay below
[D1's 100-parameter limit](https://developers.cloudflare.com/d1/platform/limits/).
Multiple statements may be needed. A pin requires a verified complete list.

Recompute the digest and check every advertised ID before publishing. Missing,
extra or inconsistent rows within a pinned revision fail the build. Export the
[version 1 detail contract](2026-12-25-spec-project_data_architecture.md#milestone-store-and-static-export)
to `details/<agencyId>/<projectId>.<revision>.json`. Use array order for position.
Keep internal keys and review data out of public files. Only the update job needs
write access. A build reads D1 and Pages serves the generated files.

Keep previous versions and back up D1 independently of Git. Extend the current
agency backup and restore procedure to include the manifest. To roll back a
bad correction, restore the matching Git snapshot, metadata and pins, verify
the old D1 rows and rebuild. If D1 was lost, restore the rows from backup first.
Do not prune revisions needed by retained releases.

## Migration and acceptance cases

The initial backfill was compared against all 365 saved CAMPFIRE descriptions
and the [confirmed corrections](../../scrape_data/milestone-research/reviewed-corrections.json).
The research files retain their original scraper review flags. This review covers
only the following versions. New or changed candidates still require review.

| Agency | Snapshot projects | Reviewed lists | Unlocks | Thresholds |
| --- | ---: | ---: | ---: | ---: |
| heroines | 340 | 338 | 2,719 | 2,718 |
| madsink | 27 | 27 | 174 | 174 |

The local preview loads the 2,893 reviewed unlocks as 2,892 thresholds.
It writes the database, snapshot copies, manifests and exports to
`scrape_data/milestone-local/` by default. For the initial import, compare the
SHA-256 of the compact UTF-8 JSON array `[[projectId,finalGoalYen,revision],...]`
for each agency, sorted by project ID as text and limited to pinned lists.

- `heroines` — `92f43fbbd8a5386ac80111171503c733b9e8b86e61cbf826285882029ef35b5a`
- `madsink` — `493344f7291d757e63983ce25da6b996f1fe5ef0c4e722033359d95a455c676e`

### Acceptance cases

- Keep `979262` and `956389` in the snapshot with unknown goals, no pin and
  no request for a missing file. Preserve their separate project notes.
- Join the two distinct unlocks in `943220`. For [892151](https://camp-fire.jp/projects/892151/view),
  keep the 2,700千円 MV production unlock and treat the upgrade sentence as a closing note.
- Append the original extra-song note on a new line in the **final** unlock
  of [970161](https://camp-fire.jp/projects/970161/view) at 7,400千円 and
  [865332](https://camp-fire.jp/projects/865332/view) at 5,300千円.
- Eleven candidate goals exceed the last unlock. For `837039`, retain the
  900千円 unlock and 1,100,000円 goal without inventing a milestone.
  For `671658`, preserve the confirmed 2,300,000円 goal.
- Round-trip all approved lists, compare export bytes across repeat builds,
  simulate a partial write, retry it, and rebuild the previous revision.
  Check cross-agency isolation, missing rows, invalid amounts and changed text.
  Verify on D1 before production use.
