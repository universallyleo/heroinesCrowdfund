# Project data architecture

**Status** `spec` · **Feature** `project_data_architecture`

Created and finalized 2026-12-25 in Japan.

The catalogue keeps its per-agency JSON snapshots and GitHub Pages deployment.
The snapshots supply every value needed to compare projects, including the organizer’s
final goal. A separate database holds the milestone list for each project. GitHub
Actions exports that list as a static file that the browser loads on opening 内訳.

This is a design decision. The current app still reads only the existing snapshots.
Database provisioning, data collection, migration and deployment require separate
implementation work. See the [table specification](2026-12-24-spec-responsive_catalogue.md)
and the [implemented agency contract](2026-09-10-implemented-multiple_agency.md).

## Data ownership

| Information                                                                                   | Authoritative source                                   | When the browser needs it                      |
| --------------------------------------------------------------------------------------------- | ------------------------------------------------------ | ---------------------------------------------- |
| Project URL, title, subject, event, dates, completion status, reported funding and supporters | Existing agency JSON                                   | On agency selection                            |
| Every reward price and count, including offered zeros                                         | Existing `pricePatrons` in agency JSON                 | On agency selection                            |
| Organizer’s final goal in whole yen                                                           | New `finalGoalYen` in agency JSON                      | On agency selection, even while 内訳 is closed |
| Rank, duration, average, reward subtotal, difference, ratios and available prices             | Derived from the selected snapshot                     | On the client as the view changes              |
| Ordered milestone thresholds and what each unlocks                                            | Details database, published as per-project static JSON | Only when that project’s 内訳 is opened        |

Milestones are the only additional database content in this scope. Keep member
information, rewards and financial totals in their current snapshots. No separate
summary database or second hand-maintained version of the same records is needed.
A milestone describes what the project unlocks at a **total funding threshold**.
A リターン describes what someone receives for selecting a **pledge price**.
These amounts have different meanings even if they happen to be equal.

Use [the registry](../../src/lib/data/agencies.json) to resolve ownership and paths.
Keep `heroines` and `madsink` independent. The selector reads `heroines/imaginate`
and `MAD’S iNK`. Derive the CAMPFIRE project ID as a decimal string from
`https://camp-fire.jp/projects/{projectId}/view`. Join by project ID within the
owning agency. Validate ownership before export. The current processed row `id`
is an array index and can change when projects are inserted.

## What counts as the final goal

Read the organizer’s emphasized list or table in the body of the CAMPFIRE page.
**Ignore CAMPFIRE’s own 100% target** throughout collection, validation and display.
The amount raised, the highest reward price and the highest milestone already reached
also have no bearing on the stated final goal.

1. Identify the section pairing cumulative funding thresholds with achievements.
   Scope extraction to that section. Normalize yen symbols, commas, spacing and
   threshold markers. Preserve the source order and the meaning of each unlock.
2. For heroines/imaginate, read the amount in the closing threshold statement,
   for example `¥8,600,000以上ご支援いただいた場合は…`. The stored value is
   `8600000`. Allow equivalent phrasing, including an extra 〜 or を.
   A final `¥…〜` sentence describing how additional funding will be used also
   establishes the threshold, even without 以上. When there is no separate closing
   statement, use the highest listed achievement. Check each agency’s wording independently.
3. A closing explanation of how excess funding will be used can repeat the last
   threshold. Count the actual unlock once. Preserve multiple distinct unlocks
   at an identical threshold. A repeated threshold alone cannot establish a duplicate.
4. If the closing amount conflicts with the list, the section is incomplete or the
   intended endpoint is ambiguous, flag it for review. Preserve any verified value.
   Otherwise leave it unknown. Never substitute a platform target or infer a goal
   from unrelated yen amounts elsewhere on the page.

For [project 671658](https://camp-fire.jp/projects/671658/view), the user chose the
listed 2,300,000円 achievement over the conflicting 2,100,000円 closing statement.
Keep both source statements and the confirmation in the review data.

Use these source examples as acceptance cases for collection. They are independent
of whether a project raised enough to reach the final threshold.

| Project                                                          | Organizer’s final goal | What to verify                                                                               |
| ---------------------------------------------------------------- | ---------------------: | -------------------------------------------------------------------------------------------- |
| [白空こあい · 977796](https://camp-fire.jp/projects/977796/view) |            8,600,000円 | Ignore the platform’s 1,000,000円. Retain the last stage-decoration upgrade once.            |
| [小熊まむ · 990003](https://camp-fire.jp/projects/990003/view)   |            7,400,000円 | Accept the variation in the closing threshold wording.                                       |
| [那月邪夢 · 925699](https://camp-fire.jp/projects/925699/view)   |            2,500,000円 | Read the MAD’S iNK achievement list and its 以降 wording. Ignore the platform’s 3,000,000円. |

## Data contracts

### Committed agency snapshots

Keep [HEROINES](../../src/lib/data/heroinesCF.json) and
[MAD’S iNK](../../src/lib/data/agencies/madsink/projects.json) in their current locations.
Add `finalGoalYen` at the project root. Accept a positive, safe integer in yen or
`null`. Treat a missing field on older records as unknown. Carry it through Python
validation, staging and the field selection in [processAgencyData](../../src/lib/procData.js).
Existing records and all calculations work while goals are being backfilled.

For project `977796`, the additional field is `"finalGoalYen": 8600000`.
The complete list of thresholds and descriptions stays outside this snapshot.
The final threshold may also appear as a real unlock in the list. Derive both
representations from the same reviewed source and check them together on updates.
A known goal may be published before the full list is available.

### Milestone store and static export

Cloudflare D1 is the planned database for the existing Cloudflare account.
Only the update and export workflow needs database access. Keep credentials in the
workflow environment. GitHub Pages serves the app and public static files.
There is no visitor-facing Worker, database connection or runtime API.

The logical key for a milestone is agency, project ID and position in the organizer’s
list. Store the threshold as a number in thousands of yen and retain the source's
plain-text Japanese description of the unlock. Join unlocks at the same threshold
in source order with ` + `, as specified in the [D1 schema](2026-12-26-spec-d1_milestones.md).
When an amount is not divisible by 1,000, preserve its fractional thousand-yen value.
Convert reviewed final-goal candidates to whole yen for the snapshot's `finalGoalYen`.
Technical keys and revision
metadata can be stored alongside those fields. The table schema and export tooling
are implementation choices.

Publish one file per project with a verified list. The following example uses
illustrative data to show the complete file shape.

```json
{
	"schemaVersion": 1,
	"agencyId": "heroines",
	"projectId": "123456",
	"milestones": [
		{ "amountThousandYen": 100, "unlock": "イベント開催" },
		{ "amountThousandYen": 500, "unlock": "オリジナル衣装制作" }
	]
}
```

Array order carries the position. Validate the schema, agency, project ID, positive
amounts that represent whole yen, and nonempty text. Keep internal notes and source HTML out of
the public files. An uncollected list has no published file. A missing file that
the release advertised is a loading error.

## Updating and publishing

```mermaid
flowchart LR
  A[Manual GitHub Actions update] --> B[Validate project data]
  B --> C[Agency JSON with final goal]
  B --> D[Milestone database]
  C --> E[Static Pages build]
  D --> F[Export reviewed lists]
  F --> E
  E --> G[Table on agency selection]
  E --> H[Milestone file on opening 内訳]
```

1. Keep the existing manual, per-agency [update workflow](../../.github/workflows/update-data.yml).
   Collect goal and milestone candidates alongside project data. Stage changes before
   writing. A dry run produces a report and performs no persistent database or
   repository writes. Missing optional details must not discard a valid project.
2. Preserve the existing validation, backups, progress, no-op and serialization
   rules. Never erase a verified list because a scrape failed. Report ambiguous
   cases for review. Historical records need a targeted backfill since the current
   discovery process skips stored completed projects even during a full scan.
3. Publish a matched snapshot and export revision. A goal edit changes the agency
   JSON. A milestone-only edit also changes public content and must trigger the
   [Pages build](../../.github/workflows/build.yml) even if the table values are
   identical. Advance the affected agency’s content date only for actual changes.
   Keep サイト更新 tied to the build date.
4. Generate the public files for all agencies in the same deployment as the app.
   Record which export revision belongs to the release so a rebuild can reproduce
   it. A suitable implementation is to pin a reviewed revision per agency in Git,
   retain that revision in the database, and export it during the build. An
   incomplete update cannot replace the last published release. Retry without
   duplicating milestones. Keep recoverable backups of both stores.
5. Validate the export against the selected commit before deployment. Reject
   mismatched ownership, missing advertised files or inconsistent goals. Keep
   the existing protection against deploying a superseded commit. If a required
   export fails, leave the previous site available. Restore the matching snapshot,
   metadata and milestone revision together during recovery.

## Browser behaviour

- Preserve lazy agency loading, in-session caching, the default 20 rows and
  client-side filtering, ranking, sorting and pagination across all matching
  projects. None of those operations needs milestone content.
- Make availability discoverable at build time. One implementation is a generated
  map from project ID to a versioned filename such as
  `details/heroines/977796.<revision>.json`. Only the reference is needed with
  the selected agency. Resolve paths under the configured SvelteKit base path,
  including the GitHub Pages repository subdirectory.
- Opening 内訳 immediately shows locally available funding and reward data.
  Fetch only that project’s advertised file. With no reference, omit the milestone
  section and issue no request. Leave a known final goal visible in either case.
- Share in-flight requests and cache valid results by agency, project ID and
  export revision for the session. A late response must never populate another
  row, switch agencies or reopen a collapsed panel. Allow retries after failure.
- Render the list only within 内訳. Keep loading and retry messages in Japanese
  and local to that section. Display the reviewed description as text. Do not
  include milestones in the initial script bundle, local agency JSON, comparison
  columns, sort keys or filters.

## Acceptance checks for implementation

- Load legacy and updated records together. An unknown goal remains distinct from
  zero. Test the source cases above, a repeated closing threshold, two distinct
  unlocks at one threshold and a contradictory list requiring review.
- Inspect requests on a cold page load, agency switch, filter, sort and page change.
  Confirm zero milestone payloads and zero browser database calls. Open a known
  project twice and verify one successful file transfer. Open an uncollected
  project and verify none.
- Test a missing advertised file, malformed response, wrong project ID, retry,
  rapid collapse and agency switching. The locally computed breakdown remains usable.
- Exercise a dry run, a no-op, a milestone-only revision, a goal correction, an
  interrupted export and a recovery. Confirm matching release data, correct
  timestamps, unchanged unrelated agencies and working paths in the Pages build.
